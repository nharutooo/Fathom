# ライブラリの呼び出し
import requests, re
from bs4 import BeautifulSoup
import ssl
import socket
from urllib.parse import urlparse
from thefuzz import fuzz
from newspaper import Article
import csv
from googleapiclient.discovery import build
from janome.tokenizer import Tokenizer

API_KEY = "AIzaSyAnPhxZ_FOMrQ7IodXflzmuIUI92E_fhvI"
CSE_ID = "4696ce71a56774cef"

# ==========================================================
# Part 1: サイト信頼性分析（土台）の関数群
# ==========================================================

def get_title(url):
    """URLからタイトルを取得する"""
    try:
        response = requests.get(url, timeout=5)
        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.string if soup.title else "タイトル不明"
        return f"{title}"
    except Exception as e:
        return f"エラー: {e}"

def check_https(url):
    """HTTPS接続かどうかを判定する"""
    if url.startswith("https://"):
        return "https"
    else:
        return "http"

def check_last_modified(url):
    """最終更新日を取得する"""
    try:
        response = requests.head(url, timeout=5)
        last_modified = response.headers.get("Last-Modified")
        if last_modified:
            return f"最終更新日: {last_modified}"
        else:
            return "最終更新日は見つかりませんでした。"
    except Exception as e:
        return f"エラー: {e}"

def check_status(url):
    """HTTPステータスコードを取得する"""
    try:
        response = requests.get(url, timeout=5)
        return f"{response.status_code}"
    except Exception as e:
        return f"サイトにアクセスできません: {e}"

def is_valid_url(url):
    """URLが有効かどうかを判定する"""
    url_pattern = re.compile(r"^https?://[^\s]+$")
    if not url_pattern.match(url):
        return False, "⚠️ URLの形式が正しくありません。http(s):// から始めてください。"
    try:
        response = requests.head(url, timeout=5)
        if 200 <= response.status_code < 400:
            return True, ""
        else:
            return False, f"⚠️ URLは存在しないか、アクセスできません (ステータスコード: {response.status_code})"
    except Exception as e:
        return False, f"⚠️ URLのチェック中にエラーが発生しました: {e}"

def get_certificate_info(domain):
    """証明書の組織名と発行者CAを取得する"""
    context = ssl.create_default_context()
    try:
        with context.wrap_socket(socket.socket(), server_hostname=domain) as conn:
            conn.settimeout(5.0)
            conn.connect((domain, 443))
            cert = conn.getpeercert()
            subject = dict(x[0] for x in cert.get('subject', []))
            organization = subject.get('organizationName', '(企業名なし)')
            issuer = dict(x[0] for x in cert.get('issuer', []))
            ca = issuer.get('organizationName', '(発行者不明)')
            return {"org_name": organization, "issuer": ca}
    except Exception:
        return {"org_name": "🚨 取得失敗", "issuer": "🚨 取得失敗"}

def get_hostname_from_url(url):
    """URLからホスト名を取得する"""
    parsed_url = urlparse(url)
    return parsed_url.netloc

def normalize_ca_name(name):
    """比較のためにCA名を正規化する"""
    if not isinstance(name, str): return ""
    name = name.lower()
    remove_list = [',', '.', 'inc', 'ltd', 'co', 'gmbh', '/']
    for item in remove_list:
        name = name.replace(item, '')
    return " ".join(name.split())

def check_certificate_trust(issuer_name, included_ca_owners):
    """発行者CAが信頼リストに含まれるか、文字列類似度で判定する"""
    normalized_issuer = normalize_ca_name(issuer_name)
    if not normalized_issuer: return 0
    for ca_owner in included_ca_owners:
        normalized_ca = normalize_ca_name(ca_owner)
        if fuzz.token_set_ratio(normalized_issuer, normalized_ca) > 90:
            return 25
    return 0

def get_certificate_issuer_name(url):
    """証明書の発行者CA名を取得する"""
    try:
        hostname = get_hostname_from_url(url)
        context = ssl.create_default_context()
        with context.wrap_socket(socket.socket(), server_hostname=hostname) as conn:
            conn.settimeout(5.0)
            conn.connect((hostname, 443))
            cert = conn.getpeercert()
            issuer = dict(x[0] for x in cert.get('issuer', []))
            return issuer.get('organizationName', '')
    except Exception:
        return ""

def get_certificate_validation_type(url):
    """証明書の種類（EV/OV/DV）を判別する"""
    try:
        hostname = urlparse(url).hostname
        if not hostname: return "ホスト名が不正です"
        context = ssl.create_default_context()
        with context.wrap_socket(socket.socket(), server_hostname=hostname) as conn:
            conn.settimeout(5.0)
            conn.connect((hostname, 443))
            cert = conn.getpeercert()
            subject = dict(x[0] for x in cert.get('subject', []))
            organization = subject.get('organizationName', None)
            locality = subject.get('localityName', None)
            country = subject.get('countryName', None)
            if not organization:
                return "🌐ドメイン認証(DV)証明書"
            elif organization and locality and country:
                return "🔐拡張認証(EV)証明書"
            else:
                return "🏢企業認証(OV)証明書"
    except Exception as e:
        return f"証明書タイプの判別に失敗しました"

def load_trusted_cas_from_allcerts(file_path):
    """CCADBのCSVから信頼済みCAのリストを読み込む"""
    ca_fields = {"Microsoft Status", "Mozilla Status", "Apple Status", "Chrome Status", "Adobe Status"}
    trusted_cas = set()
    try:
        with open(file_path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                for field in ca_fields:
                    if row.get(field, "").strip().lower() == "included":
                        trusted_cas.add(row["CA Owner"].strip())
    except Exception:
        pass
    return trusted_cas

def load_trusted_domains(file_path):
    """信頼できるドメインとスコアをCSVから読み込む"""
    domain_scores = {}
    try:
        with open(file_path, newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                domain_scores[row['domain']] = int(row['score'])
    except Exception as e:
        print(f"ドメインリストの読み込みエラー: {e}")
    return domain_scores

def get_score_comment(score):
    """スコアに応じてコメントを返す"""
    if score >= 85:
        return "✅ 非常に信頼性の高いサイトです！安心して利用できます。"
    elif score >= 65:
        return "👍 信頼性は高いですが、少し注意が必要です。内容をよく確認しましょう。"
    elif score >= 40:
        return "⚠️ 注意が必要です。特に個人情報の入力などは慎重に行ってください。"
    else:
        return "🚨 信頼性が著しく低い、または危険なサイトの可能性があります。利用は推奨されません。"

def get_score_evaluation(score):
    """スコアに応じて「信頼」「注意」「危険」の評価を返す"""
    if score >= 65:
        return "信頼"
    elif score >= 40:
        return "注意"
    else:
        return "危険"

def calculate_score(url, all_included_cas, domain_data):
    """サイトの信頼性スコアを計算するメイン関数"""

    # 1. CAの評価
    issuer_name = get_certificate_issuer_name(url)
    ca_score = check_certificate_trust(issuer_name, all_included_cas)
    ca_explanation = "✅ 信頼できる認証局です！" if ca_score > 0 else "⚠️ あまり信頼できない認証局です…注意してください。"

    # 2. 証明書の種類 (CAの評価結果に依存)
    cert_score = 0
    if ca_score > 0:
        cert_type = get_certificate_validation_type(url)
        if cert_type.startswith("🔐"): cert_score = 30
        elif cert_type.startswith("🏢"): cert_score = 20
        elif cert_type.startswith("🌐"): cert_score = 5
        cert_explanation = ("★★★★★ とても信頼できます！安心してください！" if cert_score == 30 else
                            "★★★★☆ かなり信頼できます！稀に危険な場合もあるので少し注意が必要です。" if cert_score == 20 else
                            "★★☆☆☆ あまり信頼できません…注意してください。" if cert_score == 5 else
                            "☆☆☆☆☆ 不明な証明書タイプです。")
    else:
        cert_type = "🚨 認証局が信頼できないため、評価できません"
        cert_explanation = "🚨 認証局が信頼できないため、評価できません。"

    # 3. ドメインの評価
    hostname = get_hostname_from_url(url)
    domain_score = 0
    domain_explanation = "⚠️ 一般的なドメインです。内容に注意しましょう。"
    if hostname:
        for domain, score_value in domain_data.items():
            if hostname.endswith(domain):
                domain_score = score_value
                domain_explanation = "✅ 信頼性の高いドメインです。"
                break
    
    # 4. SSL/TLS接続の評価
    https_score = 15 if url.startswith("https://") else 0
    https_result = check_https(url)
    https_explanation = "✅ 安全な接続です！" if https_score > 0 else "⚠️ 危険な接続です…注意してください。"

    # 5. ステータスコードの評価
    try:
        response = requests.get(url, timeout=5)
        status = response.status_code
        status_score = 5 if 200 <= status < 400 else 0
        status_desc = ("✅ サイトは正常です！" if 200 <= status < 300 else
                        "⚠️ サイトは正常ですが少し注意が必要です。" if 300 <= status < 400 else
                        "🚨 サイトはエラーです。")
    except:
        status = "接続失敗"
        status_score = 0
        status_desc = "🚨 サイトに接続できませんでした。"

    # 6. 最終更新日の評価
    try:
        response = requests.head(url, timeout=5)
        last_modified_header = response.headers.get("Last-Modified")
        if last_modified_header:
            lastmod_score = 5
            lastmod_result = f"最終更新日: {last_modified_header}"
        else:
            lastmod_score = 0
            lastmod_result = "最終更新日は見つかりませんでした。"
    except:
        lastmod_score = 0
        lastmod_result = "エラーにより取得できませんでした。"
    lastmod_explanation = "✅ 最終更新日が明示されています！" if lastmod_score > 0 else "⚠️ 最終更新日が不明です…情報が古い可能性があります。"

    # --- ステップ2：表示したい順番に score_details のリストを組み立てる ---
    score_details = []
    score_details.append({
        "項目": "発行者CA", "結果": f"{issuer_name if issuer_name else '不明'}", "説明": ca_explanation,
        "詳細": (
            "CA(認証局): Webサイトが信頼できるものであることを証明するためのSSL証明書を発行する機関です。本人確認・証明書の発行・信頼の連鎖・失効処理"
            "が主な役割になります。"
        ),
        "得点": ca_score, "満点": 25
    })
    score_details.append({
        "項目": "証明書の種類", "結果": cert_type, "説明": cert_explanation,
        "詳細": (
            "<p><strong>🔐 拡張認証(EV)証明書 ★★★★★</strong><br>"
            "&nbsp&nbsp18項目の認証項目で認証され、認証局による最も厳格な審査を必要とします。DV,OV証明書の認証項目に加え、組織の稼働状態、法人格、"
            "法的実在性、住所、電話番号が審査され、申請者の雇用状態も確認が必要です。登記簿などの書類提出が必要であり、人による審査が入るため、発行に数日"
            "かかります。主に、銀行・証券・行政・大手ECサイトなどが適しています。</p><hr>"
            "<p><strong>🏢 企業認証(OV)証明書 ★★★★☆</strong><br>"
            "&nbsp&nbsp9項目の認証項目で認証され、中レベルの商用証明書とみなされています。OVの場合でも、認証局はDVと同じようなドメイン所有権を"
            "認証します。DV証明書の認証項目に加え、会社の存在、組織が正当であるかの確認が必要です。書類の確認や電話での確認などがあり、発行までに1~2営業日"
            "ほどかかります。主に、ログイン画面・ビジネスサイト・社内システムなどが適しています。</p><hr>"
            "<p><strong>🌐 ドメイン認証(DV)証明書 ★☆☆☆☆</strong><br>"
            "&nbsp&nbsp最低限の身元確認で認証される、取得がきわめて簡単な証明書であり、悪質なボットにも取得できてしまいます。認証項目はドメインの所有者の"
            "確認だけであり、コストもあまりかかりません。審査も、自動メール確認で完了し、数分〜数時間で発行されます。企業名や住所などは確認されないため、匿名"
            "運営も可能です。主に、個人ブログ・小規模サービス・テストサイト・取引を行ったり個人情報を収集したりしないWebサイトなどで使用されます。</p><hr>"
            "<p><strong>※証明書の種類によって認証レベルに違いはありますが、暗号化強度に違いはありません。</strong></p>"
        ),
        "得点": cert_score, "満点": 30
    })
    score_details.append({
        "項目": "ドメイン", "結果": hostname if hostname else "ドメイン名不明", "説明": domain_explanation,
        "詳細": "政府機関(.go.jp)や教育機関(.ac.jp)、日本企業(.co.jp)などのドメインは、取得に審査が必要なため、信頼性が高いと評価されます。",
        "得点": domain_score, "満点": 20
    })
    score_details.append({
        "項目": "SSL/TLS接続", "結果": https_result, "説明": https_explanation,
        "詳細": (
            "<p><strong>HTTP</strong><br>"
            "&nbsp&nbsp通信内容の暗号化がされておらず、名前・住所・パスワードなどといった個人情報も全てそのままの文でインターネット上を流れてしまいます。"
            "特に公共Wi-Fiでは、盗聴・傍受が非常に簡単に出来ます。また、通信内容を途中で書き換える改ざんや、開いたURLが全く別のフィッシングサイトだった"
            "というなりすましも出来てしまいます。</p><hr>"
            "<p><strong>HTTPS</strong><br>"
            "&nbsp&nbsp通信内容が暗号化されており、第三者が通信を盗聴・傍受しようとしても意味不明な文字列でしかありません。SSL証明書を通じて認証される"
            "ため、改ざんやなりすまし防止にもなります。ですが、証明書の種類の詳細に記載していた通り、証明書の中でもDV証明書の場合はあまり安全ではないため"
            "注意が必要です。</p><hr>"
            "<p><strong>現在では常時SSL化が一般化しており、http接続はセキュリティ上の懸念が強まっています。</strong></p>"
        ),
        "得点": https_score, "満点": 15
    })
    score_details.append({
        "項目": "ステータスコード", "結果": str(status), "説明": status_desc,
        "詳細": "◎200番台: 成功<br>◯300番台: リダイレクト<br>🚨400番台: クライアントエラー<br>❌500番台: サーバーエラー",
        "得点": status_score, "満点": 5
    })
    score_details.append({
        "項目": "最終更新日", "結果": lastmod_result, "説明": lastmod_explanation,
        "詳細": (
            "&nbsp&nbsp最終更新日は、情報が新しい・定期的に更新されており運営者が情報をしっかり管理している、という証拠になります。"
            "<br>&nbsp&nbspただし、意図的に記載をしていないサイトもあります。"
        ),
        "得点": lastmod_score, "満点": 5
    })

    # --- ステップ3：最終的なスコアとコメントを計算して返す ---
    score = cert_score + ca_score + domain_score + https_score + status_score + lastmod_score
    score_comment = get_score_comment(score)
    score_evaluation = get_score_evaluation(score)
    return score, score_details, score_comment, score_evaluation

# ==========================================================
# Part 2: コンテンツ分析（フェイクニュース判定)
# ==========================================================

def check_cross_references(title, current_url):
    """記事のタイトルで検索し、信頼できる情報源で報じられているか確認する (CSE API利用)"""
    # 信頼できる情報源のドメインリスト
    trusted_sources = [
            # --- 全国紙・通信社 ---
            'asahi.com',       # 朝日新聞
            'yomiuri.co.jp',   # 読売新聞
            'mainichi.jp',     # 毎日新聞
            'nikkei.com',      # 日本経済新聞
            'sankei.com',      # 産経新聞
            'kyodo.co.jp',     # 共同通信
            'jiji.com',        # 時事通信
            '47news.jp',       # 47NEWS (地方紙連合)

            # --- テレビ局系 ---
            'nhk.or.jp',       # NHK
            'tbs.co.jp',       # TBS / JNN
            'fnn.jp',          # フジテレビ / FNN
            'tv-asahi.co.jp',  # テレビ朝日 / ANN
            'ntv.co.jp',       # 日本テレビ / NNN
            'news24.jp',       # 日テレNEWS24
            'tv-tokyo.co.jp',  # テレビ東京

            # --- 主要地方紙 (ブロック紙含む) ---
            'hokkaido-np.co.jp', # 北海道新聞
            'kahoku.co.jp',      # 河北新報
            'tokyo-np.co.jp',    # 東京新聞
            'chunichi.co.jp',    # 中日新聞
            'kobe-np.co.jp',     # 神戸新聞 (兵庫)
            'nishinippon.co.jp', # 西日本新聞
            'okinawatimes.co.jp',# 沖縄タイムス
            'ryukyushimpo.jp',   # 琉球新報

            # --- 信頼性の高いビジネス・IT・総合 ---
            'diamond.jp',      # ダイヤモンド・オンライン
            'toyokeizai.net',  # 東洋経済オンライン
            'presidents.jp',   # プレジデントオンライン
            'itmedia.co.jp',   # ITmedia
            'cnet.com',        # CNET Japan
            'gizmodo.jp',      # GIZMODO
            'wired.jp',        # WIRED
            'natgeo.com',      # ナショナルジオグラフィック
            'oricon.co.jp',    # ORICON NEWS (エンタメ系の大手)

            # --- 国際メディア ---
            'reuters.com',     # ロイター
            'bloomberg.co.jp', # ブルームバーグ
            'apnews.com',      # AP通信
            'afpbb.com',       # AFP
            'bbc.com',         # BBC
            'cnn.co.jp',       # CNN
            'wsj.com',         # ウォール・ストリート・ジャーナル
            'time.com'         # TIME
    ]
    found_sources = []
    
    try:
        t = Tokenizer()
        tokens = t.tokenize(title)
        
        keywords = []
        priority_keywords = [] # 固有名詞用

        for token in tokens:
            part = token.part_of_speech.split(',')
            word = token.surface
            
            # 1文字の単語はノイズになりやすいので捨てる (例: "日", "月", "人")
            if len(word) < 2:
                continue

            # 「名詞」のみ対象
            if part[0] == '名詞':
                # 除外したい細かい分類
                if part[1] in ['数詞', '非自立', '代名詞', '接尾', '副詞可能']:
                    continue
                
                # 「固有名詞」は超重要なので別リストへ
                if part[1] == '固有名詞':
                    priority_keywords.append(word)
                else:
                    keywords.append(word)
        
        # 固有名詞を先に、その後に一般名詞を足す
        final_keywords = priority_keywords + keywords
        
        # 欲張りすぎず、重要なトップ3〜4語くらいに絞る（AND検索のため語数が多いと0件になる）
        search_query = " ".join(final_keywords[:4])
        
        if not search_query:
            search_query = title

    except Exception as e:
        print(f"Janome Error: {e}")
        search_query = title
    # --------------------------------------------------------

    # --- ★変更点2: 今チェックしているサイトのドメインを取得 ---
    try:
        current_hostname = urlparse(current_url).hostname
    except:
        current_hostname = ""
    # ------------------------------------------------

    try:
        service = build("customsearch", "v1", developerKey=API_KEY)
        
        # --- ★変更点3: キーワード(search_query)で検索 ---
        res = service.cse().list(
            q=search_query,   # ← ここをキーワードに変更
            cx=CSE_ID, 
            num=5            # 10件チェック
        ).execute()
        
        if 'items' in res:
            for item in res['items']:
                url = item.get('link')
                if url:
                    hostname = urlparse(url).hostname
                    if hostname:
                        # 自分自身ならスキップ
                        if current_hostname and (current_hostname in hostname or hostname in current_hostname):
                            continue 
                        
                        # 信頼リストとの照合
                        for source in trusted_sources:
                            if source in hostname:
                                found_sources.append(source)
                                break
    
    except Exception as e:
        # APIキーやネットワークエラーの場合
        return {"count": -1, "sources": [], "error": f"API検索エラー: {e}"}
    
    # 重複を削除して返す
    return {"count": len(set(found_sources)), "sources": list(set(found_sources))}

def analyze_content(url):
    findings = []
    try:
        article = Article(url, language='ja')
        article.download()
        article.parse()
    except Exception as e:
        findings.append({"check_item": "記事内容の取得", "result": "🚨 失敗", "description": "記事の取得中にエラーが発生しました。", "evaluation": "評価不能", "detail": "記事の本文やタイトルを正しく取得できませんでした。"})
        return findings

    # --- ここから4項目のチェック ---

    # チェック1：著者が明記されているか？
    if article.authors:
        result_text = ", ".join(article.authors)
        findings.append({
            "check_item": "著者情報", 
            "result": result_text, # ★★★ 著者名を直接表示 ★★★
            "description": "✅ 著者が明記されています！",
            "evaluation": "✅ 信頼",
            "detail": (
                "&nbsp&nbsp著者が明記されている場合：記事の内容に誰が責任を持つのかが明確にされています。これは、信頼できる情報発信の基本的な要素です。<br>"
                "&nbsp&nbsp著者が明記されていない場合：著者が不明な記事は、発信元が意図的に身元を隠している可能性があります。誰がその情報を発信しているのか、"
                "慎重に確認する必要があります。"
            )
        })
    else:
        findings.append({
            "check_item": "著者情報", 
            "result": "表記なし", # ★★★ なければ「表記なし」 ★★★
            "description": "⚠️ 著者が明記されていません…",
            "evaluation": "⚠️ 注意",
            "detail": (
                "&nbsp&nbsp著者が明記されている場合：記事の内容に誰が責任を持つのかが明確にされています。これは、信頼できる情報発信の基本的な要素です。<br>"
                "&nbsp&nbsp著者が明記されていない場合：著者が不明な記事は、発信元が意図的に身元を隠している可能性があります。誰がその情報を発信しているのか、"
                "慎重に確認する必要があります。"
            )
        })

    # チェック2：タイトルに釣りワードがあるか？
    bait_words = ["衝撃", "悲報", "驚愕", "ヤバい", "の正体", "…の真相", "驚きの事実", "必見", "拡散希望"]
    found_bait_words = [word for word in bait_words if word in article.title]
    if found_bait_words:
        result_text = ", ".join(found_bait_words)
        findings.append({
            "check_item": "釣りワード", 
            "result": result_text, # ★★★ 見つかった釣りワードを全て表示 ★★★
            "description": "⚠️ 釣りワードが見られます…",
            "evaluation": "⚠️ 注意",
            "detail": (
                    "衝撃・悲報・驚愕といった読者の感情を過度に煽るような表現（クリックベイト）は、客観的な報道よりも、クリックさせて広告収入を得ることや、"
                    "特定の意見に誘導することを目的としている可能性があります。"
            )
        })
    else:
        findings.append({
            "check_item": "釣りワード", 
            "result": "表記なし", # ★★★ なければ「表記なし」 ★★★
            "description": "✅ 釣りワードはありません！",
            "evaluation": "✅ 信頼",
            "detail": (
                    "衝撃・悲報・驚愕といった読者の感情を過度に煽るような表現（クリックベイト）は、客観的な報道よりも、クリックさせて広告収入を得ることや、"
                    "特定の意見に誘導することを目的としている可能性があります。"
            )
        })

    # チェック3：断定的な表現が多用されていないか？
    assertive_phrases = ["絶対に", "間違いない", "100%", "〜に違いない", "断言します", "間違いなく"]
    text_content = article.text
    found_assertive_phrases = [phrase for phrase in assertive_phrases if phrase in text_content]
    assertive_count = len(found_assertive_phrases)

    if assertive_count >= 3:
        findings.append({"check_item": "断定的な表現", "result": f"検出された表現: {', '.join(found_assertive_phrases)}", "description": "🚨 断定的な表現が多用されています。", "evaluation": "🚨 危険", "detail": "「絶対に」「間違いない」といった断定的な表現が使われていると、客観的な事実よりも、筆者の強い意見や憶測を押し付けようとしている一方的な主張の可能性があります。"})
    elif assertive_count >= 1: # 1回か2回の場合
        findings.append({"check_item": "断定的な表現", "result": f"検出された表現: {', '.join(found_assertive_phrases)}", "description": "⚠️ 断定的な表現が少し見られます…", "evaluation": "⚠️ 注意", "detail": f"「絶対に」「間違いない」といった断定的な表現が使われていると、客観的な事実よりも、筆者の強い意見や憶測を押し付けようとしている一方的な主張の可能性があります。"})
    else: # 0回の場合
        findings.append({"check_item": "断定的な表現", "result": "表記なし", "description": "✅ 断定的な表現はありません！", "evaluation": "✅ 信頼", "detail": "「絶対に」「間違いない」といった断定的な表現が使われていると、客観的な事実よりも、筆者の強い意見や憶測を押し付けようとしている一方的な主張の可能性があります。"})

    # チェック4：外部情報との照合
    cross_ref_result = check_cross_references(article.title, url)
    
    if cross_ref_result["count"] == -1: # エラーが発生した場合
        findings.append({"check_item": "関連報道", "result": "🚨 判定失敗", "description": "検索中にエラーが発生しました。", "evaluation": "評価不能", "detail": "外部情報との照合中に技術的な問題が発生しました。"})
    elif cross_ref_result["count"] == 0: # 0件の場合
        findings.append({"check_item": "関連報道", "result": "0件", "description": "🚨 他の主要メディアで関連報道が見つかりません。", "evaluation": "🚨 危険", "detail": "関連報道は他の主要メディアも報じているかという、一番大事な指標になります。MAXは5件で、信頼性の高いドメインの認証局のみのため、この項目がの件数が多いほどかなり信憑性が高くなります。"})
    elif cross_ref_result["count"] == 1: # 1件の場合
        findings.append({"check_item": "関連報道", "result": "1件の信頼できるソース", "description": "⚠️ 他の主要メディアでの報道が少数です…", "evaluation": "⚠️ 注意", "detail": f"関連報道は他の主要メディアも報じているかという、一番大事な指標になります。MAXは5件で、信頼性の高いドメインの認証局のみのため、この項目がの件数が多いほどかなり信憑性が高くなります。"})
    else: # 2件以上の場合
        findings.append({"check_item": "関連報道", "result": f"{cross_ref_result['count']}件の信頼できるソース", "description": "✅ 他の主要メディアでも報じられています！", "evaluation": "✅ 信頼", "detail": "関連報道は他の主要メディアも報じているかという、一番大事な指標になります。MAXは5件で、信頼性の高いドメインの認証局のみのため、この項目がの件数が多いほどかなり信憑性が高くなります。"})

    return findings

def get_overall_content_evaluation(findings):
    """コンテンツ分析の全項目から、総合評価を決定する関数"""
    evaluations = [f['evaluation'] for f in findings]
    # 1. 「評価不能」が一つでもあれば、総合評価も「評価不能」
    if "評価不能" in evaluations:
        return "評価不能"
    
    # 2. 「危険」が一つでもあれば、総合評価は「危険」
    if "🚨 危険" in evaluations:
        return "危険"
    
    # 3. 「注意」の数を数え、2つ以上あれば「注意」
    caution_count = evaluations.count("⚠️ 注意")
    if caution_count >= 2:
        return "注意"
        
    # 4. 上記以外（「危険」がなく、「注意」が1つ以下）の場合は「信頼」
    return "信頼"

def get_overall_evaluation_comment(evaluation):
    """コンテンツの総合評価に応じて、解説コメントを返す"""
    if evaluation == "信頼":
        return "✅ 非常に信頼性の高い内容です！安心して閲覧できます。"
    elif evaluation == "注意":
        return "⚠️ 信頼性は高いですが、少し注意が必要です。内容をよく確認しましょう。"
    elif evaluation == "危険":
        return "🚨 信頼性が著しく低いか、誤情報である可能性が高いです。"
    else: # 評価不能などの場合
        return "記事の内容を分析できませんでした。"
