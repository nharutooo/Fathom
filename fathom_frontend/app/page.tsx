"use client";

import React, { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion"; // AnimatePresenceを追加
import { useDropzone } from "react-dropzone";

// --- 画像拡大表示用のモーダルコンポーネント (新規追加) ---
const ImageModal = ({
  src,
  onClose,
}: {
  src: string | null;
  onClose: () => void;
}) => {
  if (!src) return null;
  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm"
        onClick={onClose} // 背景クリックで閉じる
      >
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.9, opacity: 0 }}
          className="relative max-w-4xl max-h-[90vh] p-2"
          onClick={(e) => e.stopPropagation()} // 画像クリックでは閉じない
        >
          {/* 閉じるボタン */}
          <button
            onClick={onClose}
            className="absolute -top-10 -right-10 text-white hover:text-gray-300 bg-white/10 rounded-full p-2 transition-colors z-10"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
              strokeWidth={2}
              stroke="currentColor"
              className="w-6 h-6"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>

          {/* 拡大画像 */}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={src}
            alt="Full preview"
            className="max-h-[90vh] max-w-full object-contain rounded-lg shadow-2xl border border-white/10"
          />
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
};

// --- 各カードのコンポーネント ---

// 1. テキスト分析カード (ボタン内蔵・UI改善版)
const TextAnalysisCard = () => {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const handleAnalyze = async () => {
    if (!url) return;
    setIsLoading(true);
    // 少しだけロード時間を演出してから遷移 (UX向上)
    await new Promise((resolve) => setTimeout(resolve, 800));
    router.push(`/result?url=${encodeURIComponent(url)}`);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter") {
      handleAnalyze();
    }
  };

  return (
    <motion.div
      whileHover={{ y: -5 }}
      className="bg-white/5 border border-white/10 rounded-2xl p-8 backdrop-blur-sm h-full flex flex-col justify-between group hover:border-blue-500/50 transition-colors"
    >
      <div>
        <div className="flex items-center gap-3 mb-4">
          <span className="text-4xl">📑</span>
          <h2 className="text-2xl font-bold font-anton text-gray-200">
            記事・ニュース分析
          </h2>
        </div>
        <p className="text-gray-400 mb-6 text-sm leading-relaxed">
          ニュース記事やブログのURLを入力してください。
          <br />
          AIが「信頼性」「バイアス」「著者の背景」を瞬時に調査します。
        </p>
      </div>

      {/* 入力エリア (ボタン内蔵型) */}
      <div className="relative w-full">
        <input
          type="text"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="https://example.com/article..."
          disabled={isLoading}
          className="w-full bg-black/40 border border-white/20 rounded-xl py-4 pl-5 pr-14 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all disabled:opacity-50"
        />

        {/* 送信ボタン (入力欄の中に配置) */}
        <button
          onClick={handleAnalyze}
          disabled={!url || isLoading}
          className={`
            absolute right-2 top-1/2 -translate-y-1/2 p-2 rounded-lg transition-all
            ${
              !url || isLoading
                ? "text-gray-600 cursor-not-allowed"
                : "bg-blue-600 text-white hover:bg-blue-500 shadow-lg shadow-blue-900/50 active:scale-95"
            }
          `}
        >
          {isLoading ? (
            // ローディング中のスピナー
            <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            // 紙飛行機アイコン
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M14 5l7 7m0 0l-7 7m7-7H3"
              />
            </svg>
          )}
        </button>
      </div>
    </motion.div>
  );
};

// --- 型定義 ---
type AnalysisResult = {
  ai_score: number;
  label: string;
  level: "safe" | "warning" | "fake" | "info";
  comment: string;
  detail?: { label: string; score: number }[];
  processed_image?: string;
};

// モードの定義を追加
type AnalysisMode = "ai" | "ela"; // ela = Error Level Analysis (改ざん検知)

// 2. 画像分析カード (日本語化修正版)
const ImageAnalysisCard = () => {
  const [file, setFile] = useState<File | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [mode, setMode] = useState<AnalysisMode>("ai");

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles[0]) {
      setFile(acceptedFiles[0]);
      setResult(null);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "image/*": [] },
    multiple: false,
    noClick: !!file,
  });

  const handleAnalyze = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!file) return;

    setIsLoading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const endpoint =
        mode === "ela"
          ? "http://127.0.0.1:5000/api/analyze-ela"
          : "http://127.0.0.1:5000/api/analyze-image";

      const response = await fetch(endpoint, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) throw new Error("Server Error");

      const data = await response.json();

      if (mode === "ela") {
        setResult({
          ai_score: 0,
          label: "NOISE ANALYSIS",
          level: "info",
          comment: data.description,
          detail: [],
          processed_image: data.processed_image,
        });
      } else {
        setResult(data);
      }
    } catch (error) {
      console.error(error);
      alert("エラーが発生しました。");
    } finally {
      setIsLoading(false);
    }
  };

  const handleRemoveFile = (e: React.MouseEvent) => {
    e.stopPropagation();
    setFile(null);
    setResult(null);
  };

  const previewUrl = file ? URL.createObjectURL(file) : null;

  const displayScore = result
    ? result.level === "safe"
      ? 1 - result.ai_score
      : result.ai_score
    : 0;

  return (
    <>
      <ImageModal
        src={isModalOpen ? previewUrl : null}
        onClose={() => setIsModalOpen(false)}
      />

      {/* @ts-expect-error: 型定義回避 */}
      <motion.div
        whileHover={!file ? { y: -5 } : {}}
        {...getRootProps()}
        className={`
          relative border rounded-2xl p-6 backdrop-blur-sm transition-all h-full flex flex-col min-h-[500px]
          ${isDragActive ? "bg-green-500/20 border-green-500" : "bg-white/5 border-white/10"}
          ${file ? "cursor-default" : "cursor-pointer hover:bg-white/10"}
        `}
      >
        <input {...getInputProps()} />

        {/* ヘッダー */}
        <div className="flex flex-col gap-4 mb-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className="text-3xl">🖼️</span>
              <h2 className="text-xl font-bold font-anton text-gray-200">
                画像分析
              </h2>
            </div>
            {result && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  setFile(null);
                  setResult(null);
                }}
                className="text-xs text-gray-400 hover:text-white underline z-20"
              >
                別の画像を分析
              </button>
            )}
          </div>

          {/* タブ切り替え */}
          <div
            className="flex bg-black/40 p-1 rounded-lg border border-white/10 relative z-20"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setMode("ai")}
              className={`flex-1 py-2 text-xs font-bold rounded-md transition-all ${
                mode === "ai"
                  ? "bg-gray-700 text-white shadow-md"
                  : "text-gray-500 hover:text-gray-300"
              }`}
            >
              🤖 AI検知
            </button>
            <button
              onClick={() => setMode("ela")}
              className={`flex-1 py-2 text-xs font-bold rounded-md transition-all ${
                mode === "ela"
                  ? "bg-blue-600/80 text-white shadow-md"
                  : "text-gray-500 hover:text-gray-300"
              }`}
            >
              🔍 改ざん検知
            </button>
          </div>
        </div>

        {/* コンテンツエリア */}
        <div className="flex-grow flex flex-col relative">
          {/* A. 画像未選択 */}
          {!file && (
            <div className="flex-grow flex flex-col justify-center items-center text-center opacity-70">
              <div className="text-4xl mb-4">⬇️</div>
              <p className="text-sm text-gray-400">
                画像をドラッグ&ドロップ
                <br />
                またはタップして選択
              </p>
            </div>
          )}

          {/* B. 画像選択済み */}
          {file && previewUrl && (
            <div className="w-full flex flex-col h-full animate-in fade-in duration-500">
              {/* プレビュー画像 */}
              <div
                className="relative w-full h-48 rounded-lg overflow-hidden border border-white/20 bg-black/50 cursor-zoom-in mb-4 group shrink-0"
                onClick={() => setIsModalOpen(true)}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={previewUrl}
                  alt="preview"
                  className="w-full h-full object-contain"
                />

                {!result && !isLoading && (
                  <button
                    onClick={handleRemoveFile}
                    className="absolute top-2 right-2 bg-red-500/80 hover:bg-red-600 text-white rounded-full p-1 z-20"
                  >
                    <svg
                      className="w-4 h-4"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M6 18L18 6M6 6l12 12"
                      />
                    </svg>
                  </button>
                )}
              </div>

              {/* モード: AI検知 */}
              {mode === "ai" && (
                <>
                  {!result && !isLoading && (
                    <div className="mt-auto">
                      <button
                        onClick={handleAnalyze}
                        className="w-full py-4 bg-green-600 hover:bg-green-500 text-white rounded-xl font-bold shadow-lg shadow-green-900/40 transition-all active:scale-95"
                      >
                        AI生成チェックを実行
                      </button>
                    </div>
                  )}

                  {isLoading && (
                    <div className="flex-grow flex flex-col items-center justify-center py-4 space-y-3">
                      <div className="w-10 h-10 border-4 border-green-500 border-t-transparent rounded-full animate-spin"></div>
                      <p className="text-sm text-green-400 animate-pulse font-mono">
                        AI解析中...
                      </p>
                    </div>
                  )}

                  {result && (
                    <motion.div
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="bg-black/40 rounded-xl p-4 border border-white/10 flex-grow flex flex-col justify-between"
                    >
                      <div className="flex justify-between items-center mb-4">
                        <span className="text-gray-400 text-xs uppercase tracking-wider font-bold">
                          判定結果
                        </span>
                        {result.level === "safe" ? (
                          <span className="bg-green-500/20 text-green-400 px-3 py-1 rounded-full text-sm font-bold border border-green-500/30 shadow-[0_0_10px_rgba(74,222,128,0.2)]">
                            ✅ 実写画像
                          </span>
                        ) : (
                          <span className="bg-purple-500/20 text-purple-400 px-3 py-1 rounded-full text-sm font-bold border border-purple-500/30 shadow-[0_0_10px_rgba(192,132,252,0.2)]">
                            🤖 AI生成
                          </span>
                        )}
                      </div>

                      <div className="mb-4">
                        <div className="flex justify-between text-xs mb-1">
                          <span className="text-gray-400">判定信頼度</span>
                          <span className="text-white font-mono text-lg">
                            {(displayScore * 100).toFixed(1)}%
                          </span>
                        </div>
                        <div className="h-3 bg-gray-700/50 rounded-full overflow-hidden backdrop-blur-sm">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${displayScore * 100}%` }}
                            transition={{ duration: 1, ease: "easeOut" }}
                            className={`h-full shadow-[0_0_10px_currentColor] ${result.level === "safe" ? "bg-green-500 text-green-500" : "bg-purple-500 text-purple-500"}`}
                          />
                        </div>
                      </div>

                      <div className="text-xs text-gray-300 leading-relaxed bg-white/5 p-3 rounded-lg border border-white/5 overflow-y-auto max-h-[80px]">
                        <div className="flex gap-2">
                          <span className="text-lg">💡</span>
                          <div>{result.comment}</div>
                        </div>
                      </div>
                    </motion.div>
                  )}
                </>
              )}

              {/* モード: 改ざん検知 (ELA) */}
              {mode === "ela" && (
                <>
                  {!result && !isLoading && (
                    <div className="mt-auto">
                      <div className="bg-blue-500/10 p-4 rounded-xl border border-blue-500/20 mb-4">
                        <h3 className="text-blue-400 font-bold text-sm mb-1">
                          ノイズ解析
                        </h3>
                        <p className="text-xs text-gray-400">
                          画像の「ノイズ（粒子）」を抽出します。
                          <br />
                          合成された箇所はノイズの質感が周囲と不一致になります。
                        </p>
                      </div>
                      <button
                        onClick={handleAnalyze}
                        className="w-full py-4 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-bold shadow-lg shadow-blue-900/40 transition-all active:scale-95"
                      >
                        改ざんチェックを実行
                      </button>
                    </div>
                  )}

                  {isLoading && (
                    <div className="flex-grow flex flex-col items-center justify-center py-4 space-y-3">
                      <div className="w-10 h-10 border-4 border-blue-500 border-t-transparent rounded-full animate-spin"></div>
                      <p className="text-sm text-blue-400 animate-pulse font-mono">
                        解析中...
                      </p>
                    </div>
                  )}

                  {result && result.processed_image && (
                    <div className="flex-grow flex flex-col animate-in fade-in">
                      <div className="relative w-full flex-grow rounded-xl overflow-hidden border border-blue-500/30 bg-black min-h-[200px]">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={result.processed_image}
                          alt="ELA Result"
                          className="w-full h-full object-contain"
                        />
                        <div className="absolute bottom-0 left-0 right-0 bg-black/60 p-2 text-xs text-blue-200 text-center backdrop-blur-sm">
                          解析結果（白く浮き出ている箇所に注意）
                        </div>
                      </div>
                      <div className="mt-4 p-3 bg-blue-900/20 rounded-lg border border-blue-500/20">
                        <p className="text-xs text-blue-100">
                          💡 {result.comment}
                        </p>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      </motion.div>
    </>
  );
};

// 3. 動画分析カード (日本語化修正版)
const VideoAnalysisCard = () => {
  const [file, setFile] = useState<File | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<{
    label: string;
    comment: string;
    level: string;
    ai_score: number;
  } | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles[0]) {
      setFile(acceptedFiles[0]);
      setResult(null);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "video/*": [] },
    multiple: false,
    noClick: !!file,
  });

  const handleAnalyze = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!file) return;

    setIsLoading(true);
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://127.0.0.1:5000/api/analyze-video", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) throw new Error("Server Error");

      const data = await response.json();
      setResult(data);
    } catch (error) {
      console.error(error);
      alert("エラーが発生しました。");
    } finally {
      setIsLoading(false);
    }
  };

  const handleRemoveFile = (e: React.MouseEvent) => {
    e.stopPropagation();
    setFile(null);
    setResult(null);
  };

  const previewUrl = file ? URL.createObjectURL(file) : null;

  return (
    <motion.div
      whileHover={!file ? { y: -5 } : {}}
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      {...(getRootProps() as any)}
      className={`
        relative border rounded-2xl p-6 backdrop-blur-sm transition-all h-full flex flex-col min-h-[500px]
        ${isDragActive ? "bg-purple-500/20 border-purple-500" : "bg-white/5 border-white/10"}
        ${file ? "cursor-default" : "cursor-pointer hover:bg-white/10"}
      `}
    >
      <input {...getInputProps()} />

      {/* ヘッダー */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-3">
          <span className="text-3xl">🎥</span>
          <h2 className="text-xl font-bold font-anton text-gray-200">
            動画分析
          </h2>
        </div>
        {file && (
          <button
            onClick={(e) => {
              e.stopPropagation();
              setFile(null);
              setResult(null);
            }}
            className="text-xs text-gray-400 hover:text-white underline z-20"
          >
            別の動画を分析
          </button>
        )}
      </div>

      {/* コンテンツエリア */}
      <div className="flex-grow flex flex-col relative justify-center">
        {!file && (
          <div className="flex flex-col items-center text-center opacity-70">
            <div className="text-4xl mb-4">⬇️</div>
            <p className="text-sm text-gray-400">
              動画ファイル(.mp4など)を
              <br />
              ドラッグ&ドロップ
            </p>
          </div>
        )}

        {file && previewUrl && (
          <div className="w-full flex flex-col h-full animate-in fade-in duration-500">
            {/* 動画プレビュー */}
            <div className="relative w-full rounded-lg overflow-hidden border border-white/20 bg-black/50 mb-4 group shrink-0">
              <video
                src={previewUrl}
                controls
                className="w-full max-h-[250px] object-contain"
              />

              {!isLoading && !result && (
                <button
                  onClick={handleRemoveFile}
                  className="absolute top-2 right-2 bg-red-500/80 hover:bg-red-600 text-white rounded-full p-1 z-20"
                >
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              )}
            </div>

            {/* 分析ボタン */}
            {!isLoading && !result && (
              <div className="mt-auto">
                <button
                  onClick={handleAnalyze}
                  className="w-full py-4 bg-purple-600 hover:bg-purple-500 text-white rounded-xl font-bold shadow-lg shadow-purple-900/40 transition-all active:scale-95"
                >
                  Deepfakeチェックを実行
                </button>
              </div>
            )}

            {/* ローディング */}
            {isLoading && (
              <div className="flex-grow flex flex-col items-center justify-center py-4 space-y-3">
                <div className="w-10 h-10 border-4 border-purple-500 border-t-transparent rounded-full animate-spin"></div>
                <p className="text-sm text-purple-400 animate-pulse font-mono">
                  フレーム解析中...
                  <br />
                  <span className="text-xs text-gray-500">
                    (時間がかかる場合があります)
                  </span>
                </p>
              </div>
            )}

            {/* 結果表示 */}
            {result && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-black/40 rounded-xl p-4 border border-white/10 mt-auto flex flex-col gap-3"
              >
                <div className="flex justify-between items-center">
                  <span className="text-xs text-gray-400 font-bold uppercase">
                    判定結果
                  </span>
                  {result.label.includes("AI") ? (
                    <span className="bg-purple-500/20 text-purple-400 px-3 py-1 rounded-full text-sm font-bold border border-purple-500/30">
                      🤖 AI生成
                    </span>
                  ) : (
                    <span className="bg-green-500/20 text-green-400 px-3 py-1 rounded-full text-sm font-bold border border-green-500/30">
                      ✅ 実写映像
                    </span>
                  )}
                </div>

                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-gray-400">判定信頼度</span>
                    <span className="text-white font-mono text-lg">
                      {(
                        (result.label.includes("AI")
                          ? result.ai_score
                          : 1 - result.ai_score) * 100
                      ).toFixed(1)}
                      %
                    </span>
                  </div>
                  <div className="h-2 bg-gray-700/50 rounded-full overflow-hidden">
                    <div
                      style={{
                        width: `${(result.label.includes("AI") ? result.ai_score : 1 - result.ai_score) * 100}%`,
                      }}
                      className={`h-full ${result.level === "fake" ? "bg-purple-500" : "bg-green-500"}`}
                    />
                  </div>
                </div>

                <div className="bg-white/5 p-3 rounded-lg border border-white/5 text-xs text-gray-300">
                  💡 {result.comment}
                </div>
              </motion.div>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
};

// --- メインページコンポーネント ---
export default function Home() {
  return (
    <div className="min-h-screen text-white font-poppins selection:bg-green-500/30 overflow-x-hidden">
      <main className="relative z-10 container mx-auto px-6 py-10 flex flex-col items-center justify-center min-h-[90vh]">
        {/* タイトルセクション */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
          className="text-center mb-12"
        >
          <h1 className="text-7xl md:text-9xl font-bold font-anton tracking-wider bg-clip-text text-transparent bg-gradient-to-b from-white to-gray-500">
            Fathom
          </h1>
        </motion.div>

        {/* グリッドレイアウト */}
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.2 }}
          className="grid grid-cols-1 md:grid-cols-2 gap-6 w-full max-w-5xl"
        >
          {/* 上段：テキスト分析 (2カラム分使う) */}
          <div className="md:col-span-2">
            <TextAnalysisCard />
          </div>

          {/* 下段：画像分析 (左) */}
          <div className="h-full">
            <ImageAnalysisCard />
          </div>

          {/* 下段：動画分析 (右) */}
          <div className="h-full">
            <VideoAnalysisCard />
          </div>
        </motion.div>
      </main>
    </div>
  );
}
