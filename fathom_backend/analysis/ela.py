# fathom_backend/analysis/ela.py

from PIL import Image, ImageFilter, ImageChops, ImageOps, ImageEnhance
import io
import base64

def perform_ela(image_file):
    try:
        # 1. 画像を開く（オリジナル用と解析用）
        original = Image.open(image_file).convert('RGB')
        
        # 処理用にグレースケール化
        gray = original.convert('L')

        # 2. ノイズ抽出（High Pass Filter）
        blurred = gray.filter(ImageFilter.GaussianBlur(radius=3))
        diff = ImageChops.difference(gray, blurred)

        # 3. ノイズを強調する
        # そのままだと暗すぎるので、極端に明るく持ち上げる
        extrema = diff.getextrema()
        max_diff = extrema[1] if extrema else 0
        if max_diff == 0: max_diff = 1
        scale = 255.0 / max_diff
        
        # ガンマ補正っぽく、弱いノイズは無視して強いノイズだけ残す（閾値処理）
        # x * scale で正規化したあと、さらに強調
        noise_map = diff.point(lambda x: 0 if x * scale < 20 else x * scale * 5)

        # 4. ヒートマップ（着色）レイヤーを作成
        # ノイズがある部分を「赤〜黄色」に、ない部分を「黒」にする
        heatmap = ImageOps.colorize(noise_map, black="black", white="#ff0055", mid="#ffff00")

        # 5. 【ここが変更点】元の画像と重ね合わせる
        # 元画像を少し暗くする（発光を目立たせるため）
        darkened_original = ImageEnhance.Brightness(original).enhance(0.3)
        
        # ヒートマップを「加算合成（Screenモード）」のように重ねる
        # 黒い部分は元の画像が見え、色のついた部分は光って見える
        combined = ImageChops.add(darkened_original, heatmap)

        # 6. Base64変換
        output_buffer = io.BytesIO()
        combined.save(output_buffer, format='PNG')
        img_str = base64.b64encode(output_buffer.getvalue()).decode('utf-8')
        
        return f"data:image/png;base64,{img_str}"

    except Exception as e:
        print(f"Analysis Error: {e}")
        return None