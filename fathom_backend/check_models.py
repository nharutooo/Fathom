import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# .envからキーを読み込む
api_key = os.getenv("GEMINI_API_KEY")
print(f"Checking key: {api_key[:10]}...") # キーの最初の10文字だけ表示

if not api_key:
    print("❌ APIキーが読み込めませんでした。.envを確認してください。")
else:
    genai.configure(api_key=api_key)
    try:
        print("🔍 利用可能なモデルを探しています...")
        models = genai.list_models()
        found = False
        for m in models:
            if 'generateContent' in m.supported_generation_methods:
                print(f"✅ 使用可能: {m.name}")
                found = True
        
        if not found:
            print("⚠️ generateContentに対応したモデルが見つかりませんでした。キーの種類が違う可能性があります。")
            
    except Exception as e:
        print(f"❌ エラーが発生しました: {e}")