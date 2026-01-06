from django.shortcuts import render
from django.http import JsonResponse, HttpRequest
import json

# 移植したロジックを読み込む
from .logic import (
    is_valid_url,
    calculate_score,
    analyze_content,
    get_overall_content_evaluation,
    get_overall_evaluation_comment
)

# 起動時に読み込んだCSVデータを読み込む
from .data_loader import ALL_INCLUDED_CAS, DOMAIN_DATA

def api_analyze(request: HttpRequest):
    """
    Chrome拡張機能から呼び出されるAPI
    Flaskの /api/analyze と同じ動作をする
    """
    # 1. URLパラメータを取得
    url_to_analyze = request.GET.get('url', '')
    if not url_to_analyze:
        return JsonResponse({"error": "URLが指定されていません。"}, status=400)
    
    # 2. URLを検証
    valid, message = is_valid_url(url_to_analyze)
    if not valid:
        return JsonResponse({"error": message}, status=400)

    # 3. 分析を実行
    try:
        # --- サイト信頼性分析 ---
        # 起動時に読み込んだデータをここで使う
        site_score, site_details, site_comment, site_evaluation = calculate_score(
            url_to_analyze, 
            ALL_INCLUDED_CAS, 
            DOMAIN_DATA
        )
        
        # --- コンテンツ分析 ---
        content_findings = analyze_content(url_to_analyze)
        content_overall = get_overall_content_evaluation(content_findings)
        content_comment = get_overall_evaluation_comment(content_overall)
        
        # 4. Flaskの時と全く同じ形式でJSONレスポンスを作成
        response_data = {
            "site_reliability": {
                "score": site_score,
                "comment": site_comment,
                "details": site_details,
                "evaluation": site_evaluation
            },
            "content_analysis": {
                "findings": content_findings,
                "overall": content_overall,
                "comment": content_comment
            }
        }
        return JsonResponse(response_data)
    
    except Exception as e:
        return JsonResponse({"error": f"分析中に予期せぬエラーが発生しました: {str(e)}"}, status=500)