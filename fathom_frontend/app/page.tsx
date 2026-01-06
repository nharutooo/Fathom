"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import type { ChangeEvent, FormEvent } from "react";

export default function Home() {
  const [url, setUrl] = useState<string>("");
  const [history, setHistory] = useState<string[]>([]);
  const router = useRouter();

  useEffect(() => {
    const saved = localStorage.getItem("fathom_url_history");
    if (saved) {
      // eslint-disable-next-line react-hooks/exhaustive-deps
      setHistory(JSON.parse(saved) as string[]);
    }
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!url) return;

    const newHistory = [url, ...history.filter((h) => h !== url)].slice(0, 10);
    setHistory(newHistory);
    localStorage.setItem("fathom_url_history", JSON.stringify(newHistory));

    router.push(`/result?url=${encodeURIComponent(url)}`);
  };

  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8 relative z-10">
      {/* ↓↓↓ ここが変わります！ ↓↓↓
         text-7xl: 文字を大きく
         font-anton: かっこいいフォントに
         drop-shadow-lg: 影をつけて浮き上がらせる
      */}
      <h1 className="text-7xl md:text-9xl font-anton text-white mb-8 md:mb-12 drop-shadow-lg text-center animate-fade-in-up">
        Fathom
      </h1>

      <form
        onSubmit={handleSubmit}
        className="w-full max-w-2xl flex flex-col items-center gap-6 md:gap-8"
      >
        <div className="flex flex-col items-center gap-2">
          <label
            htmlFor="url"
            className="text-lg md:text-xl font-poppins text-gray-200 font-medium"
          >
            URLを入力してください
          </label>
          <span className="text-green-500 text-2xl animate-bounce">↓</span>
        </div>

        {/* ↓↓↓ ここが変わります！ ↓↓↓
           bg-white/10: 背景を半透明に
           backdrop-blur-md: すりガラス効果
           rounded-2xl: 角を丸く
        */}
        <input
          type="text"
          name="url"
          id="url"
          required
          autoComplete="off"
          placeholder="https://example.com"
          list="url_history"
          value={url}
          onChange={(e: ChangeEvent<HTMLInputElement>) =>
            setUrl(e.target.value)
          }
          className="w-full px-6 py-4 md:px-8 md:py-5 text-lg md:text-xl bg-white/10 backdrop-blur-md border border-white/20 rounded-2xl text-white placeholder-gray-400 focus:outline-none focus:border-green-500 focus:ring-2 focus:ring-green-500/50 transition-all shadow-xl"
        />

        <button
          type="submit"
          className="px-8 py-3 md:px-12 md:py-4 bg-green-600 hover:bg-green-500 text-white font-bold text-lg md:text-xl rounded-full shadow-lg transform hover:scale-105 transition-all duration-300"
        >
          Check Reliability
        </button>

        <datalist id="url_history">
          {history.map((item, index) => (
            <option key={index} value={item} />
          ))}
        </datalist>
      </form>
    </main>
  );
}
