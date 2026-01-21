import cv2
import numpy as np
import os
import tempfile
from PIL import Image
# ★ここ修正: logic.py から共通関数を読み込む
from .logic import predict_image 

def analyze_video_frames(video_file):
    """
    動画を受け取り、フレームごとにAI判定を行い、総合結果を返す
    """
    temp_path = None
    try:
        # 1. 動画ファイルを一時保存
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tfile:
            for chunk in video_file.chunks():
                tfile.write(chunk)
            temp_path = tfile.name

        # 2. 動画を開く
        cap = cv2.VideoCapture(temp_path)
        if not cap.isOpened():
            return {"error": "動画を開けませんでした"}

        fps = cap.get(cv2.CAP_PROP_FPS) # 1秒あたりのコマ数
        if fps <= 0: fps = 30 # 万が一取得できなかった場合の保険
        
        frame_count = 0
        ai_scores = [] 
        checked_frames = 0

        # 3. フレームを読み進める
        while True:
            ret, frame = cap.read()
            if not ret:
                break 

            # 1秒に1回だけチェック (負荷軽減)
            # fpsが小数の場合もあるのでintにキャスト
            check_interval = int(fps)
            if check_interval < 1: check_interval = 1

            if frame_count % check_interval == 0:
                # OpenCV(BGR) -> Pillow(RGB)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb_frame)

                # ★logic.py の共通AI関数を使う
                result = predict_image(pil_image)
                score = result.get('ai_score', 0)
                
                ai_scores.append(score)
                checked_frames += 1

            frame_count += 1

        cap.release()

        # 4. 総合判定
        if not ai_scores:
            return {"error": "解析できるフレームがありませんでした"}

        avg_score = sum(ai_scores) / len(ai_scores)
        
        # 判定基準（動画はノイズが多いので、少し厳しめに60%以上をクロとする等調整可）
        is_fake = avg_score > 0.5
        
        level = "fake" if is_fake else "safe"
        label = "AI GENERATED" if is_fake else "REAL VIDEO"
        
        # コメント生成
        percent = avg_score * 100
        if is_fake:
            comment = f"映像の{percent:.1f}%にAI生成特有の痕跡が検出されました。Deepfakeの可能性があります。"
        else:
            comment = f"AI生成の痕跡は検出されませんでした（検知率: {percent:.1f}%）。実写映像の可能性が高いです。"

        return {
            "status": "success",
            "ai_score": avg_score,
            "frames_checked": checked_frames,
            "label": label,
            "level": level,
            "comment": comment
        }

    except Exception as e:
        print(f"Video Analysis Error: {e}")
        return {"error": str(e)}
    finally:
        # 一時ファイルの削除
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except:
                pass