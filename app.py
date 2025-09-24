# ライブラリの呼び出し
from flask import Flask, request, render_template, redirect, jsonify
from flask_cors import CORS
from main import (
    get_title,
    calculate_score,
    is_valid_url,
    analyze_content,
    get_overall_content_evaluation,
    get_overall_evaluation_comment, 
    load_trusted_cas_from_allcerts,
    load_trusted_domains
)

app = Flask(__name__)
CORS(app) # CORSを有効にする

# ▼▼▼ サーバー起動時に一度だけCSVを読み込む処理を追加 ▼▼▼
print("Loading trusted CA and domain data... This may take a moment.")
ALL_INCLUDED_CAS = load_trusted_cas_from_allcerts("data/AllCertificateRecordsReport.csv")
DOMAIN_DATA = load_trusted_domains("data/trusted_domains.csv")
print("Data loading complete. Server is ready.")

# ===================================
# Webページ用のルート
# ===================================

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/result", methods=["GET", "POST"])
def result():
    url = None
    if request.method == 'POST':
        url = request.form.get("url")
    else:
        url = request.args.get("url")

    if not url:
        return render_template("result.html", error="URLが指定されていません。")
    
    valid, message = is_valid_url(url)
    if not valid:
        return render_template("result.html", error=message)
    
    try:
        # --- サイト信頼性分析 ---
        site_score, site_details, site_comment, site_evaluation = calculate_score(url, ALL_INCLUDED_CAS, DOMAIN_DATA)
        
        # --- コンテンツ分析 ---
        content_findings = analyze_content(url)
        # ★★★ コンテンツの総合評価を計算 ★★★
        content_overall = get_overall_content_evaluation(content_findings)
        # ★★★ 総合評価に応じたコメントを取得 ★★★
        content_comment = get_overall_evaluation_comment(content_overall)

        return render_template("result.html", 
                                url=url, 
                                title=get_title(url),
                                site_reliability={
                                    "score": site_score,
                                    "comment": site_comment,
                                    "details": site_details,
                                    "evaluation": site_evaluation,
                                },
                                content_analysis={
                                    "findings": content_findings,
                                    "overall": content_overall, # ★★★ 総合評価をHTMLに渡す ★★★
                                    "comment": content_comment # ★★★ 生成したコメントをHTMLに渡す ★★★
                                })
    except Exception as e:
        return render_template("result.html", error=f"分析中に予期せぬエラーが発生しました: {str(e)}")

# ===================================
# 拡張機能用のAPIルート
# ===================================

@app.route("/api/analyze")
def api_analyze():
    url_to_analyze = request.args.get('url', '')
    if not url_to_analyze:
        return jsonify({"error": "URLが指定されていません。"}), 400
    valid, message = is_valid_url(url_to_analyze)
    if not valid:
        return jsonify({"error": message}), 400

    try:
        site_score, site_details, site_comment, site_evaluation = calculate_score(url_to_analyze, ALL_INCLUDED_CAS, DOMAIN_DATA)
        content_findings = analyze_content(url_to_analyze)
        # ★★★ コンテンツの総合評価を計算 ★★★
        content_overall = get_overall_content_evaluation(content_findings)
        # ★★★ 新しい関数を呼び出し、コメントを生成 ★★★
        content_comment = get_overall_evaluation_comment(content_overall)
        
        response_data = {
            "site_reliability": {
                "score": site_score,
                "comment": site_comment,
                "details": site_details,
                "evaluation": site_evaluation
            },
            "content_analysis": {
                "findings": content_findings,
                "overall": content_overall, # ★★★ 総合評価をJSONに追加 ★★★
                "comment": content_comment # ★★★ 生成したコメントをJSONに追加 ★★★
            }
        }
        return jsonify(response_data)
    except Exception as e:
        return jsonify({"error": f"分析中にエラーが発生しました: {str(e)}"}), 500

# ===================================
# サーバーの起動
# ===================================

if __name__ == "__main__":
    app.run(debug=True)

