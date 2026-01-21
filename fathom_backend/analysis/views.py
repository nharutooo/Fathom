from django.shortcuts import render
from django.http import JsonResponse, HttpRequest
import json
import hashlib
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache
from .logic import analyze_uploaded_image
from .ela import perform_ela
from .video import analyze_video_frames

# 移植したロジックを読み込む
# ★ここに OVERALL_EVAL_DETAIL を追加しました
from .logic import (
    is_valid_url,
    calculate_score,
    analyze_content,
    get_overall_content_evaluation,
    get_overall_evaluation_comment,
    OVERALL_EVAL_DETAIL 
)

# 起動時に読み込んだCSVデータを読み込む
from .data_loader import ALL_INCLUDED_CAS, DOMAIN_DATA

def api_analyze(request: HttpRequest):
    """
    Chrome拡張機能およびWeb版から呼び出されるAPI
    キャッシュ機能を追加済み
    """
    # 1. URLパラメータを取得
    url_to_analyze = request.GET.get('url', '')
    if not url_to_analyze:
        return JsonResponse({"error": "URLが指定されていません。"}, status=400)
    
    # 2. URLを検証
    valid, message = is_valid_url(url_to_analyze)
    if not valid:
        return JsonResponse({"error": message}, status=400)

    # ==========================================
    # キャッシュ確認ロジック
    # ==========================================
    url_hash = hashlib.md5(url_to_analyze.encode('utf-8')).hexdigest()
    cache_key = f"cache_full_analysis_{url_hash}"

    cached_data = cache.get(cache_key)
    if cached_data:
        print(f"🚀 コンテンツ分析キャッシュヒット: {url_to_analyze}")
        return JsonResponse(cached_data)

    print(f"🤖 新規コンテンツ分析開始: {url_to_analyze}")
    # ==========================================

    # 3. 分析を実行
    try:
        # --- サイト信頼性分析 ---
        # ★ここで5つ目の戻り値 (site_total_detail) を受け取るように修正
        site_score, site_details, site_comment, site_evaluation, site_total_detail = calculate_score(
            url_to_analyze, 
            ALL_INCLUDED_CAS, 
            DOMAIN_DATA
        )
        
        # --- コンテンツ分析 ---
        content_findings = analyze_content(url_to_analyze)
        content_overall = get_overall_content_evaluation(content_findings)
        content_comment = get_overall_evaluation_comment(content_overall)
        
        # 4. JSONレスポンスを作成
        response_data = {
            "site_reliability": {
                "score": site_score,
                "comment": site_comment,
                "details": site_details,
                "evaluation": site_evaluation,
                "total_detail": site_total_detail  # ★ここに追加（合計スコアの詳細）
            },
            "content_analysis": {
                "findings": content_findings,
                "overall": content_overall,
                "comment": content_comment,
                "overall_detail": OVERALL_EVAL_DETAIL # ★ここに追加（総合評価の詳細）
            }
        }

        # ==========================================
        # 結果をキャッシュに保存 (1週間)
        # ==========================================
        cache.set(cache_key, response_data, timeout=60 * 60 * 24 * 7)
        print("💾 コンテンツ分析結果をキャッシュに保存しました")

        return JsonResponse(response_data)
    
    except Exception as e:
        print(f"Error: {e}")
        # エラー詳細をコンソールに出すとデバッグしやすいです
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": f"分析中に予期せぬエラーが発生しました: {str(e)}"}, status=500)
    
@csrf_exempt
def analyze_url(request):
    if request.method == 'GET':
        url = request.GET.get('url')
        if not url:
            return JsonResponse({'error': 'No URL provided'}, status=400)

        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
        cache_key = f"cache_text_{url_hash}"

        cached_result = cache.get(cache_key)
        if cached_result:
            print(f"🚀 キャッシュヒット: {url}")
            return JsonResponse(cached_result, safe=False)

        print(f"🤖 新規分析開始: {url}")
        results = analyze_content(url)

        cache.set(cache_key, results, timeout=60 * 60 * 24 * 7)

        return JsonResponse(results, safe=False)

    return JsonResponse({'error': 'Method not allowed'}, status=405)
    
@csrf_exempt
def analyze_image(request):
    """画像分析 (AI検知) - キャッシュ対応版"""
    if request.method == 'POST':
        file = request.FILES.get('file')
        if not file:
            return JsonResponse({'error': 'No file provided'}, status=400)

        file_content = file.read()
        file_hash = hashlib.md5(file_content).hexdigest()
        cache_key = f"cache_image_{file_hash}"
        
        file.seek(0)

        cached_result = cache.get(cache_key)
        if cached_result:
            print("🚀 画像キャッシュヒット！")
            return JsonResponse(cached_result)

        result = analyze_uploaded_image(file)
        
        if "error" not in result:
             cache.set(cache_key, result, timeout=60 * 60 * 24 * 7)

        return JsonResponse(result)

    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def analyze_ela(request):
    """改ざん検知 (ノイズ解析) API"""
    if request.method == 'POST':
        file = request.FILES.get('file')
        if not file:
            return JsonResponse({'error': 'No file provided'}, status=400)

        processed_image = perform_ela(file)

        if processed_image:
            return JsonResponse({
                'status': 'success',
                'processed_image': processed_image,
                'description': '画像のノイズレベルを可視化しました。赤や黄色に強く光っている境界線や領域は、編集ソフトで加工された痕跡である可能性があります。'
            })
        else:
            return JsonResponse({'error': 'Processing failed'}, status=500)

    return JsonResponse({'error': 'Method not allowed'}, status=405)

@csrf_exempt
def analyze_video(request):
    """動画分析 (Deepfake検知) - キャッシュ対応版"""
    if request.method == 'POST':
        file = request.FILES.get('file')
        if not file:
            return JsonResponse({'error': 'No file provided'}, status=400)

        chunk = file.read(10 * 1024 * 1024) 
        file_hash = hashlib.md5(chunk).hexdigest()
        cache_key = f"cache_video_{file_hash}"
        
        file.seek(0)

        cached_result = cache.get(cache_key)
        if cached_result:
            print("🚀 動画キャッシュヒット！")
            return JsonResponse(cached_result)

        result = analyze_video_frames(file)

        if "error" in result:
            return JsonResponse(result, status=500)
        
        cache.set(cache_key, result, timeout=60 * 60 * 24 * 7)
        
        return JsonResponse(result)

    return JsonResponse({'error': 'Method not allowed'}, status=405)