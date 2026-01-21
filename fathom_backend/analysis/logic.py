import os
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
from dotenv import load_dotenv
import google.generativeai as genai
import json
from transformers import pipeline
from PIL import Image
import io

# promptsファイルがない場合の対策
try:
    from .prompts import get_few_shot_prompt
except ImportError:
    def get_few_shot_prompt(): return ""

load_dotenv()

# ==========================================
# 設定とAPIキー
# ==========================================
SEARCH_API_KEY = os.getenv("SEARCH_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
CSE_ID = "4696ce71a56774cef"

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# ==========================================
# 総合評価・合計スコアの固定詳細文 (HTML)
# ==========================================
TOTAL_SCORE_DETAIL = """
<p><strong>85点以上: 非常に信頼性が高い</strong><br>
HTTPS、信頼できるCA、適切なドメインなど、セキュリティと信頼性に関する主要な項目をクリアしています。安心して情報を閲覧したり、サービスを利用したりできます。</p>
<hr>
<p><strong>65〜84点: 高い信頼性</strong><br>
全体的に信頼できますが、証明書の種類がドメイン認証(DV)であったり、最終更新日が不明であったりするなど、いくつかの小さな注意点が含まれます。一般的な情報収集には問題ありませんが、重要な取引の前には詳細を確認することをおすすめします。</p>
<hr>
<p><strong>40〜64点: 注意が必要</strong><br>
信頼性にいくつかの懸念事項が見られます。HTTPS化されていない、信頼リストにないCAから証明書が発行されているなどの可能性があります。このサイトで個人情報を入力したり、金銭的な取引を行ったりするのは慎重になるべきです。</p>
<hr>
<p><strong>39点以下: 信頼性が低い・危険</strong><br>
サイトの信頼性に関する重要な項目で問題が検出されました。フィッシングサイトやマルウェアサイトの可能性も否定できません。セキュリティリスクが高いため、このサイトの利用は推奨されません。</p>
"""

OVERALL_EVAL_DETAIL = """
<p><strong>信頼:</strong><br>
危険が0かつ注意が2つ未満です。全体的にかなり信頼できる内容です。この記事は安心して信じて大丈夫だと言えます。</p>
<hr>
<p><strong>注意:</strong><br>
著者情報が不明、タイトルが扇情的であるなど、信頼性を損なう可能性のある注意点が2つ以上見られます。ただし、危険は0です。注意の項目にもよりますが、比較的信頼はできます。内容を鵜呑みにせず、慎重に読み進めることを推奨します。</p>
<hr>
<p><strong>危険:</strong><br>
断定的な表現が多用されていたり、関連情報が0件など、危険が1つ以上あり、フェイクニュースや意図的な偽情報に典型的に見られます。その情報を信じることは推奨されません。</p>
"""

# ==========================================
# AIモデルの読み込み
# ==========================================
print("⏳ 高精度画像分析AIモデル(ViT)を読み込んでいます...")
image_classifier = None
try:
    image_classifier = pipeline("image-classification", model="Organika/sdxl-detector")
    print("✅ 画像分析モデル(High-Accuracy) 読み込み完了！")
except Exception as e:
    print(f"⚠️ モデル読み込みエラー: {e}")


# ==========================================
# ★共通関数: video.pyからも呼ばれる重要な関数
# ==========================================
def predict_image(pil_image):
    """
    PIL画像を受け取り、AI生成スコア(0.0〜1.0)と詳細を返す
    """
    if image_classifier is None:
        return {"ai_score": 0, "detail": []}

    predictions = image_classifier(pil_image)
    ai_score = 0
    for p in predictions:
        label = p['label'].lower()
        if label in ['fake', 'artificial', 'ai', 'generated']:
            ai_score = p['score']
        elif label in ['real', 'human'] and p['score'] > 0.5:
            ai_score = 1.0 - p['score']
    
    return {
        "ai_score": ai_score,
        "detail": predictions
    }


# ==========================================================
# Part 1: サイト信頼性分析
# ==========================================================

def get_title(url):
    try:
        response = requests.get(url, timeout=5)
        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.text, "html.parser")
        return soup.title.string if soup.title else "タイトル不明"
    except Exception as e:
        return f"エラー: {e}"

def check_https(url):
    return "https" if url.startswith("https://") else "http"

def check_last_modified(url):
    try:
        response = requests.head(url, timeout=5)
        last_modified = response.headers.get("Last-Modified")
        return f"最終更新日: {last_modified}" if last_modified else "最終更新日は見つかりませんでした。"
    except Exception as e:
        return f"エラー: {e}"

def check_status(url):
    try:
        response = requests.get(url, timeout=5)
        return f"{response.status_code}"
    except Exception as e:
        return f"サイトにアクセスできません: {e}"

def is_valid_url(url):
    url_pattern = re.compile(r"^https?://[^\s]+$")
    if not url_pattern.match(url):
        return False, "⚠️ URLの形式が正しくありません。"
    try:
        response = requests.head(url, timeout=5)
        if 200 <= response.status_code < 400:
            return True, ""
        else:
            return False, f"⚠️ アクセスできません (ステータス: {response.status_code})"
    except Exception as e:
        return False, f"⚠️ エラーが発生しました: {e}"

def get_certificate_info(domain):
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
        return {"org_name": "取得失敗", "issuer": "取得失敗"}

def get_hostname_from_url(url):
    parsed_url = urlparse(url)
    return parsed_url.netloc

def normalize_ca_name(name):
    if not isinstance(name, str): return ""
    name = name.lower()
    remove_list = [',', '.', 'inc', 'ltd', 'co', 'gmbh', '/']
    for item in remove_list:
        name = name.replace(item, '')
    return " ".join(name.split())

def check_certificate_trust(issuer_name, included_ca_owners):
    normalized_issuer = normalize_ca_name(issuer_name)
    if not normalized_issuer: return 0
    for ca_owner in included_ca_owners:
        normalized_ca = normalize_ca_name(ca_owner)
        if fuzz.token_set_ratio(normalized_issuer, normalized_ca) > 90:
            return 25
    return 0

def get_certificate_issuer_name(url):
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
    try:
        hostname = urlparse(url).hostname
        if not hostname: return "ホスト名が不正です"
        context = ssl.create_default_context()
        with context.wrap_socket(socket.socket(), server_hostname=hostname) as conn:
            conn.settimeout(5.0)
            conn.connect((hostname, 443))
            cert = conn.getpeercert()
            subject = dict(x[0] for x in cert.get('subject', []))
            org = subject.get('organizationName', None)
            if not org:
                return "🌐ドメイン認証(DV)証明書"
            elif org and subject.get('localityName') and subject.get('countryName'):
                return "🔐拡張認証(EV)証明書"
            else:
                return "🏢企業認証(OV)証明書"
    except Exception:
        return "証明書タイプの判別に失敗しました"

def load_trusted_cas_from_allcerts(file_path):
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
    if score >= 85: return "✅ 非常に信頼性の高いサイトです！安心して利用できます。"
    elif score >= 65: return "👍 信頼性は高いですが、少し注意が必要です。"
    elif score >= 40: return "⚠️ 注意が必要です。特に個人情報の入力などは慎重に。"
    else: return "🚨 信頼性が著しく低い可能性があります。"

def get_score_evaluation(score):
    if score >= 65: return "信頼"
    elif score >= 40: return "注意"
    else: return "危険"

def calculate_score(url, all_included_cas, domain_data):
    # 1. CA
    issuer_name = get_certificate_issuer_name(url)
    ca_score = check_certificate_trust(issuer_name, all_included_cas)
    ca_expl = "✅ 信頼できる認証局です！" if ca_score > 0 else "⚠️ あまり信頼できない認証局です。"

    # 2. 証明書
    cert_score = 0
    if ca_score > 0:
        cert_type = get_certificate_validation_type(url)
        if "EV" in cert_type: cert_score = 30
        elif "OV" in cert_type: cert_score = 20
        elif "DV" in cert_type: cert_score = 5

        cert_explanation = ("★★★★★ とても信頼できます！安心してください！" if cert_score == 30 else
                            "★★★★☆ かなり信頼できます！稀に危険な場合もあるので少し注意が必要です。" if cert_score == 20 else
                            "★★☆☆☆ あまり信頼できません…注意してください。" if cert_score == 5 else
                            "☆☆☆☆☆ 不明な証明書タイプです。")
    else:
        cert_type = "🚨 信頼できない認証局です。"
        cert_explanation = "🚨 認証局が信頼できないため、評価できません。"

    # 3. ドメイン
    hostname = get_hostname_from_url(url)
    domain_score = 0
    domain_expl = "⚠️ 一般的なドメインです。"
    if hostname:
        for domain, val in domain_data.items():
            if hostname.endswith(domain):
                domain_score = val
                domain_expl = "✅ 信頼性の高いドメインです！"
                break
    
    # 4. SSL
    https_score = 15 if url.startswith("https://") else 0
    https_res = check_https(url)

    # 5. ステータス
    try:
        st = requests.get(url, timeout=5).status_code
        st_score = 5 if 200 <= st < 400 else 0
    except:
        st = "Error"
        st_score = 0

    # 6. 更新日
    try:
        res = requests.head(url, timeout=5)
        lm = res.headers.get("Last-Modified", None)
        lm_score = 5 if lm else 0
        lm_res = lm if lm else "不明"
    except:
        lm_score = 0
        lm_res = "エラー"

    score = cert_score + ca_score + domain_score + https_score + st_score + lm_score
    
    details = [
        {"項目": "発行者CA", "結果": issuer_name, "説明": ca_expl, "詳細": "CA(認証局): Webサイトが信頼できるものであることを証明するためのSSL証明書を発行する機関です。本人確認・証明書の発行・信頼の連鎖・失効処理が主な役割になります。", "得点": ca_score, "満点": 25},
        {"項目": "証明書", "結果": cert_type, "説明": cert_explanation, 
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
        ), "得点": cert_score, "満点": 30},
        {"項目": "ドメイン", "結果": hostname, "説明": domain_expl, "詳細": "政府機関(.go.jp)や教育機関(.ac.jp)、日本企業(.co.jp)などのドメインは、取得に審査が必要なため、信頼性が高いと評価されます。", "得点": domain_score, "満点": 20},
        {"項目": "SSL", "結果": https_res, "説明": "暗号化通信", 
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
        ), "得点": https_score, "満点": 15},
        {"項目": "ステータス", "結果": str(st), "説明": "接続状態","詳細": "◎200番台: 成功<br>◯300番台: リダイレクト<br>🚨400番台: クライアントエラー<br>❌500番台: サーバーエラー", "得点": st_score, "満点": 5},
        {"項目": "更新日", "結果": lm_res, "説明": "鮮度",
         "詳細": (
            "&nbsp&nbsp最終更新日は、情報が新しい・定期的に更新されており運営者が情報をしっかり管理している、という証拠になります。"
            "<br>&nbsp&nbspただし、意図的に記載をしていないサイトもあります。"
        ), "得点": lm_score, "満点": 5},
    ]

    return score, details, get_score_comment(score), get_score_evaluation(score), TOTAL_SCORE_DETAIL


# ==========================================================
# Part 2: コンテンツ分析 (AI Logic + Fixed Description)
# ==========================================================

def get_search_candidates(title, current_url):
    trusted_sources = [
        'asahi.com', 'yomiuri.co.jp', 'mainichi.jp', 'nikkei.com', 'sankei.com',
        'kyodo.co.jp', 'jiji.com', '47news.jp', 'nhk.or.jp', 'tbs.co.jp',
        'fnn.jp', 'tv-asahi.co.jp', 'ntv.co.jp', 'news24.jp', 'tv-tokyo.co.jp',
        'hokkaido-np.co.jp', 'kahoku.co.jp', 'tokyo-np.co.jp', 'chunichi.co.jp',
        'kobe-np.co.jp', 'nishinippon.co.jp', 'okinawatimes.co.jp', 'ryukyushimpo.jp',
        'diamond.jp', 'toyokeizai.net', 'presidents.jp', 'itmedia.co.jp',
        'cnet.com', 'gizmodo.jp', 'wired.jp', 'natgeo.com', 'oricon.co.jp',
        'reuters.com', 'bloomberg.co.jp', 'apnews.com', 'afpbb.com', 'bbc.com',
        'cnn.co.jp', 'wsj.com', 'time.com'
    ]
    candidates = [] 
    try:
        t = Tokenizer()
        tokens = t.tokenize(title)
        keywords = [token.surface for token in tokens if token.part_of_speech.startswith('名詞') and len(token.surface) > 1]
        search_query = " ".join(keywords[:5])
        if not search_query: search_query = title

        try: current_hostname = urlparse(current_url).hostname
        except: current_hostname = ""

        service = build("customsearch", "v1", developerKey=SEARCH_API_KEY)
        # ★修正：num=10 に変更
        res = service.cse().list(q=search_query, cx=CSE_ID, num=10).execute()
        
        if 'items' in res:
            for item in res['items']:
                url = item.get('link')
                item_title = item.get('title')
                snippet = item.get('snippet', '')
                if url:
                    hostname = urlparse(url).hostname
                    if hostname:
                        if current_hostname and (current_hostname in hostname or hostname in current_hostname):
                            continue 
                        for source in trusted_sources:
                            if source in hostname:
                                candidates.append(f"・{item_title} (Source: {source})\n  概要: {snippet}")
                                break
    except Exception as e:
        print(f"Search Error: {e}")
        return [] 
    
    # ★修正：最大10件まで返す
    return list(set(candidates))[:10]

def analyze_content(url):
    findings = []
    
    # 1. 記事取得
    try:
        article = Article(url, language='ja')
        article.download()
        article.parse()
        text_content = article.text
        title_content = article.title
    except Exception:
        findings.append({"check_item": "記事取得", "result": "失敗", "description": "取得エラー", "evaluation": "評価不能", "detail": "URLエラー"})
        return findings

    # 2. 検索実行 (10件検索)
    search_candidates = get_search_candidates(title_content, url)
    search_candidates_str = "\n".join(search_candidates) if search_candidates else "信頼できるソースからの関連報道は見つかりませんでした。"

    # 3. AI分析 (Gemini)
    ai_data = ask_gemini_json(title_content, text_content, search_candidates_str)

    # 4. 結果の整形
    
    # --- 著者情報 ---
    author_eval = ai_data.get("author_eval", "注意")
    if author_eval == "信頼":
        author_desc = "✅ 著者が明記されています！"
    elif author_eval == "注意":
        author_desc = "⚠️ 著者が不明または明記されていません。"
    else:
        author_desc = "🚨 著者が隠されている可能性があります。"

    findings.append({
        "check_item": "著者情報",
        "result": ai_data.get("author_result", "不明"),
        "description": author_desc,
        "evaluation": author_eval,
        "detail": ai_data.get("author_desc")
    })

    # --- 釣りワード ---
    title_eval = ai_data.get("title_eval", "注意")
    if title_eval == "信頼":
        title_desc = "✅ 釣りワードはありません！"
    elif title_eval == "注意":
        title_desc = "⚠️ 釣りワードが見られます…"
    else:
        title_desc = "🚨 悪質な釣りタイトルです。"

    title_res = ai_data.get("title_result", "なし")
    if title_res in ["なし", "None", "検出なし"]: title_res = "なし"

    findings.append({
        "check_item": "釣りワード",
        "result": title_res,
        "description": title_desc,
        "evaluation": title_eval,
        "detail": ai_data.get("title_desc")
    })

    # --- 断定的な表現 ---
    tone_eval = ai_data.get("tone_eval", "注意")
    if tone_eval == "信頼":
        tone_desc = "✅ 断定的な表現はありません！"
    elif tone_eval == "注意":
        tone_desc = "⚠️ 断定的な表現が少し見られます…"
    else:
        tone_desc = "🚨 断定的な表現が多用されています。"

    tone_res = ai_data.get("tone_result", "なし")
    if tone_res in ["なし", "None", "検出なし"]: tone_res = "なし"

    findings.append({
        "check_item": "断定的な表現",
        "result": tone_res,
        "description": tone_desc,
        "evaluation": tone_eval,
        "detail": ai_data.get("tone_desc")
    })

    # --- 関連報道 (★判定はAI評価に戻す) ---
    news_eval = ai_data.get("news_eval", "危険")
    if news_eval == "信頼":
        news_desc = "✅ 他の主要メディアでも報じられています！"
    elif news_eval == "注意":
        news_desc = "⚠️ 他の主要メディアでの報道が少数です…"
    else:
        news_desc = "🚨 他の主要メディアで関連報道が見つかりません。"
    
    news_count = len(search_candidates)
    # ★修正：分母を10件中とする
    news_res = f"{news_count}件 / 10件中"

    findings.append({
        "check_item": "関連報道",
        "result": news_res,
        "description": news_desc,
        "evaluation": news_eval,
        "detail": (
            f"【AIによる検索結果の分析】\n{ai_data.get('news_detail_comment', '詳細なし')}\n\n"
            f"--- 検索された記事 ---\n{search_candidates_str}"
        )
    })

    # --- AI総評 ---
    findings.append({
        "check_item": "AIコメント",
        "result": "詳細を参照",
        "description": "🤖 AIによる総評",
        "evaluation": "",
        "detail": ai_data.get("overall_comment", "生成失敗").replace("\n", "<br>")
    })

    return findings

# ==========================================================
# Part 3: AI分析 (Prompt)
# ==========================================================

def ask_gemini_json(title, text, search_candidates_str):
    if not GEMINI_API_KEY:
        return default_ai_error()

    model = genai.GenerativeModel('models/gemini-flash-latest')
    few_shot_examples = get_few_shot_prompt()

    prompt = f"""
    あなたはファクトチェッカーです。以下の記事を分析し、JSON形式で回答してください。

    【重要：評価のルール】
    各項目の `_eval` は、以下の3つの単語のうちのどれか1つしか使ってはいけません。
    1. **"信頼"**: 問題なし。事実ベース。
    2. **"注意"**: 少し怪しい。署名がない、少し煽っている、関連報道が1件のみ等。
    3. **"危険"**: 明らかに怪しい。過激な煽り、デマの可能性、関連報道0件。

    【出力項目の指示】
    - author_result: 著者名を抽出。なければ「不明」。
    - title_result: 見つかった釣りワード（「衝撃」「悲報」など）を列挙。なければ「なし」。
    - tone_result: 見つかった断定表現（「絶対に」「間違いない」など）を列挙。なければ「なし」。
    
    {few_shot_examples}

    【分析対象】
    タイトル: {title}
    本文（抜粋）: {text[:5000]}
    関連報道候補: {search_candidates_str}

    【出力フォーマット（JSON）】
    {{
        "author_result": "...", "author_desc": "...", "author_eval": "信頼/注意/危険",
        "title_result": "...", "title_desc": "...", "title_eval": "信頼/注意/危険",
        "tone_result": "...", "tone_desc": "...", "tone_eval": "信頼/注意/危険",
        "news_result": "...", "news_desc": "...", "news_eval": "信頼/注意/危険",
        "news_detail_comment": "...",
        "overall_comment": "..."
    }}
    """

    try:
        response = model.generate_content(prompt)
        cleaned_text = response.text.replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned_text)
    
    except Exception as e:
        print(f"AI Error: {e}")
        return default_ai_error()

def default_ai_error():
    return {
        "author_result": "判定不可", "author_desc": "エラー", "author_eval": "評価不能",
        "title_result": "判定不可", "title_desc": "エラー", "title_eval": "評価不能",
        "tone_result": "判定不可", "tone_desc": "エラー", "tone_eval": "評価不能",
        "news_result": "判定不可", "news_desc": "エラー", "news_eval": "評価不能", "news_detail_comment": "検索エラー",
        "overall_comment": "AI分析中にエラーが発生しました。"
    }

def get_overall_content_evaluation(findings):
    """
    ユーザー指定の厳格な総合評価ロジック
    """
    evaluations = [f['evaluation'] for f in findings if f['evaluation']]
    
    # 危険が一つでもあったら危険
    if "危険" in evaluations:
        return "危険"
    
    # 危険が０かつ注意が二つ以上なら注意
    if evaluations.count("注意") >= 2:
        return "注意"
        
    # 危険が０かつ注意が二つ未満なら信頼
    return "信頼"

def get_overall_evaluation_comment(evaluation):
    if evaluation == "信頼": return "✅ 非常に信頼性の高い内容です！"
    elif evaluation == "注意": return "⚠️ 少し注意が必要です。"
    elif evaluation == "危険": return "🚨 信頼性が低いです。"
    else: return "分析できませんでした。"

# ==========================================
# Part 4: 画像分析 (Common Logic)
# ==========================================
def analyze_uploaded_image(uploaded_file):
    global image_classifier 
    if image_classifier is None:
        return {"error": "AIモデルが準備できていません。サーバーのログを確認してください。"}

    try:
        image = Image.open(uploaded_file).convert("RGB")
        predictions = image_classifier(image)
        ai_score = 0
        for p in predictions:
            label = p['label'].lower()
            if label in ['fake', 'artificial', 'ai', 'generated']:
                ai_score = p['score']
            elif label in ['real', 'human'] and p['score'] > 0.5:
                ai_score = 1.0 - p['score']
        
        ai_percent = round(ai_score * 100, 1)

        if ai_percent > 90:
            result_text = "ほぼ間違いなくAI生成です"
            level = "danger"
            comment = "肉眼では判別が困難ですが、AI特有の不可視ノイズが検出されました。"
        elif ai_percent > 50:
            result_text = "AI生成の疑いが高いです"
            level = "warning"
            comment = "光の反射や背景の整合性に、AI特有の痕跡が見られます。"
        else:
            result_text = "人間が撮影/作成した可能性が高い"
            level = "safe"
            comment = "AI生成特有のパターンは検出されませんでした。"

        return {
            "ai_score": ai_percent,
            "label": result_text,
            "level": level,
            "comment": comment,
            "detail": predictions
        }

    except Exception as e:
        print(f"画像分析エラー: {e}")
        return {"error": "画像の解析に失敗しました。"}