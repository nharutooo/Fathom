"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useState, Suspense } from "react";
import Link from "next/link";
import Modal from "../../src/components/Modal";

// --- 型定義 ---
type ScoreDetail = {
  項目: string;
  結果: string;
  説明: string;
  詳細: string;
  得点: number;
  満点: number;
};

type SiteReliability = {
  score: number;
  comment: string;
  evaluation: string;
  details: ScoreDetail[];
  total_detail: string; // ★追加: 合計スコアの詳細HTML
};

type ContentFinding = {
  check_item: string;
  result: string;
  description: string;
  evaluation: string;
  detail: string;
};

type ContentAnalysis = {
  overall: string;
  comment: string;
  findings: ContentFinding[];
  overall_detail: string; // ★追加: 総合評価の詳細HTML
};

type AnalyzeResponse = {
  site_reliability: SiteReliability;
  content_analysis: ContentAnalysis;
  error?: string;
};

function ResultContent() {
  const searchParams = useSearchParams();
  const urlToCheck = searchParams.get("url");

  const [data, setData] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalContent, setModalContent] = useState("");

  const openModal = (content: string) => {
    setModalContent(content);
    setIsModalOpen(true);
  };

  useEffect(() => {
    if (!urlToCheck) {
      setLoading(false);
      return;
    }

    const fetchData = async () => {
      try {
        const res = await fetch(
          `http://127.0.0.1:5000/api/analyze?url=${encodeURIComponent(
            urlToCheck,
          )}`,
        );
        if (!res.ok) throw new Error("API Error");
        const json = await res.json();

        if (json.error) {
          setError(json.error);
        } else {
          setData(json);
        }
      } catch (err) {
        console.error(err);
        setError(
          "分析中にエラーが発生しました。バックエンド(Django)が起動しているか確認してください。",
        );
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [urlToCheck]);

  // 評価に応じたグラデーションバー
  const getEvaluationColor = (evaluation: string) => {
    if (evaluation === "信頼")
      return "bg-gradient-to-r from-green-600/90 to-green-500/90 text-white border-green-500";
    if (evaluation === "注意")
      return "bg-gradient-to-r from-yellow-500/90 to-yellow-400/90 text-black border-yellow-500";
    if (evaluation === "危険")
      return "bg-gradient-to-r from-red-600/90 to-red-500/90 text-white border-red-500";
    return "bg-gray-800 text-gray-400";
  };

  // 評価バッジの色
  const getBadgeColor = (evaluation: string) => {
    if (evaluation === "信頼")
      return "text-green-400 border-green-400 bg-green-400/10";
    if (evaluation === "注意")
      return "text-yellow-400 border-yellow-400 bg-yellow-400/10";
    if (evaluation === "危険")
      return "text-red-400 border-red-400 bg-red-400/10";
    return "text-gray-400 border-gray-400";
  };

  if (!urlToCheck)
    return (
      <div className="text-white text-center mt-20">
        URLが指定されていません。
      </div>
    );

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen text-white relative z-10">
        <div className="animate-spin rounded-full h-16 w-16 border-t-4 border-b-4 border-green-500 mb-4"></div>
        <p className="text-xl font-anton tracking-widest animate-pulse">
          分析中...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen text-white relative z-10">
        <div className="bg-red-900/50 border border-red-500 p-8 rounded-xl max-w-2xl text-center backdrop-blur-md">
          <h2 className="text-3xl font-bold mb-4">エラー</h2>
          <p className="text-xl">{error}</p>
          <Link
            href="/"
            className="inline-block mt-6 px-6 py-2 bg-white text-black font-bold rounded-full hover:bg-gray-200 transition"
          >
            トップに戻る
          </Link>
        </div>
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="min-h-screen text-white p-8 pb-20 relative z-10">
      {/* ヘッダー */}
      <div className="flex flex-col md:flex-row justify-between items-center max-w-6xl mx-auto mb-10 border-b border-white/10 pb-6 gap-4">
        <h1 className="text-4xl md:text-5xl font-anton tracking-wide drop-shadow-lg">
          分析結果
        </h1>
        <Link
          href="/"
          className="px-6 py-2 rounded-full border border-white/30 hover:bg-white/10 transition text-sm font-bold"
        >
          ← トップに戻る
        </Link>
      </div>

      <div className="max-w-6xl mx-auto space-y-16 animate-fade-in-up">
        {/* =========================================================
            1. コンテンツ分析 (AI)
           ========================================================= */}
        <section>
          <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
            <span className="text-3xl">📑</span> コンテンツ分析
          </h2>
          <div className="bg-black/40 backdrop-blur-md border border-white/20 rounded-3xl overflow-hidden shadow-2xl">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-white/5 text-gray-300 border-b border-white/10">
                  <th className="p-4 w-1/6 border-r border-white/10">
                    チェック項目
                  </th>
                  <th className="p-4 w-1/3 border-r border-white/10">結果</th>
                  <th className="p-4 border-r border-white/10">説明</th>
                  <th className="p-4 w-24 text-center">評価</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {data.content_analysis.findings.map((item, i) => (
                  <tr key={i} className="hover:bg-white/5 transition">
                    <td className="p-4 font-bold text-white border-r border-white/10">
                      {item.check_item}
                    </td>
                    <td className="p-4 break-all font-mono text-sm font-bold text-white/90 border-r border-white/10">
                      {item.result}
                    </td>
                    <td className="p-4 text-sm text-gray-300 border-r border-white/10">
                      {item.description}
                      <button
                        onClick={() => openModal(item.detail)}
                        className="ml-2 text-gray-400 hover:text-white underline text-xs cursor-pointer transition"
                      >
                        [詳細]
                      </button>
                    </td>
                    <td className="p-4 text-center">
                      <span
                        className={`inline-block px-3 py-1 border rounded-full text-xs font-bold ${getBadgeColor(
                          item.evaluation,
                        )}`}
                      >
                        {item.evaluation}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>

              <tfoot
                className={`border-t-2 border-white/20 ${getEvaluationColor(
                  data.content_analysis.overall,
                )}`}
              >
                <tr>
                  <td className="p-6 text-xl font-bold border-r border-white/20">
                    総合評価
                  </td>
                  <td className="p-6 text-4xl font-anton tracking-wider border-r border-white/20">
                    {data.content_analysis.overall}
                  </td>
                  <td className="p-6 text-lg font-bold" colSpan={2}>
                    {data.content_analysis.comment}
                    {/* ★追加: 総合評価の詳細ボタン */}
                    <button
                      onClick={() =>
                        openModal(data.content_analysis.overall_detail)
                      }
                      className="ml-3 text-white/90 hover:text-white underline text-sm cursor-pointer transition"
                    >
                      [詳細]
                    </button>
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>

        {/* =========================================================
            2. サイト信頼性分析
           ========================================================= */}
        <section>
          <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
            <span className="text-3xl">🌐</span> サイト信頼性分析
          </h2>
          <div className="bg-black/40 backdrop-blur-md border border-white/20 rounded-3xl overflow-hidden shadow-2xl">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-white/5 text-gray-300 border-b border-white/10">
                  <th className="p-4 w-1/6 border-r border-white/10">項目</th>
                  <th className="p-4 w-1/3 border-r border-white/10">結果</th>
                  <th className="p-4 border-r border-white/10">説明</th>
                  <th className="p-4 w-24 text-center">スコア</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {data.site_reliability.details.map((row, i) => (
                  <tr key={i} className="hover:bg-white/5 transition">
                    <td className="p-4 font-bold text-white border-r border-white/10">
                      {row.項目}
                    </td>
                    <td className="p-4 break-all font-mono text-sm font-bold text-white/90 border-r border-white/10">
                      {row.結果}
                    </td>
                    <td className="p-4 text-sm text-gray-300 border-r border-white/10">
                      {row.説明}
                      <button
                        onClick={() => openModal(row.詳細)}
                        className="ml-2 text-gray-400 hover:text-white underline text-xs cursor-pointer transition"
                      >
                        [詳細]
                      </button>
                    </td>
                    <td className="p-4 text-center font-bold text-lg font-mono">
                      {row.得点}
                      <span className="text-sm text-gray-500">/{row.満点}</span>
                    </td>
                  </tr>
                ))}
              </tbody>

              <tfoot
                className={`border-t-2 border-white/20 ${getEvaluationColor(
                  data.site_reliability.evaluation,
                )}`}
              >
                <tr>
                  <td className="p-6 text-xl font-bold border-r border-white/20">
                    合計スコア
                  </td>
                  <td className="p-6 text-5xl font-anton border-r border-white/20">
                    {data.site_reliability.score}
                    <span className="text-lg font-sans ml-1 opacity-70">
                      / 100
                    </span>
                  </td>
                  <td className="p-6 text-lg font-bold" colSpan={2}>
                    {data.site_reliability.comment}
                    {/* ★追加: 合計スコアの詳細ボタン */}
                    <button
                      onClick={() =>
                        openModal(data.site_reliability.total_detail)
                      }
                      className="ml-3 text-white/90 hover:text-white underline text-sm cursor-pointer transition"
                    >
                      [詳細]
                    </button>
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>
      </div>

      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)}>
        <div className="prose prose-invert max-w-none">
          <div dangerouslySetInnerHTML={{ __html: modalContent }} />
        </div>
      </Modal>
    </div>
  );
}

export default function ResultPage() {
  return (
    <Suspense
      fallback={
        <div className="text-white text-center mt-20 font-anton animate-pulse">
          ロード中...
        </div>
      }
    >
      <ResultContent />
    </Suspense>
  );
}
