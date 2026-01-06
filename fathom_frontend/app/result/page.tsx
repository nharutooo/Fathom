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

  // ↓↓↓ 2. モーダル用の状態管理を追加
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [modalContent, setModalContent] = useState("");

  // モーダルを開く関数
  const openModal = (content: string) => {
    setModalContent(content);
    setIsModalOpen(true);
  };
  // ↑↑↑

  useEffect(() => {
    if (!urlToCheck) {
      setLoading(false);
      return;
    }

    const fetchData = async () => {
      try {
        const res = await fetch(
          `http://127.0.0.1:5000/api/analyze?url=${encodeURIComponent(
            urlToCheck
          )}`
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
          "分析中にエラーが発生しました。バックエンド(Django)が起動しているか確認してください。"
        );
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [urlToCheck]);

  const getEvaluationColor = (evaluation: string) => {
    if (evaluation === "信頼")
      return "bg-gradient-to-r from-green-700 to-green-500 text-white border-green-500";
    if (evaluation === "注意")
      return "bg-gradient-to-r from-yellow-400 to-yellow-300 text-black border-yellow-500";
    if (evaluation === "危険")
      return "bg-gradient-to-r from-red-700 to-red-500 text-white border-red-500";
    return "bg-gray-800 text-gray-400";
  };

  if (!urlToCheck)
    return (
      <div className="text-white text-center mt-20">
        URLが指定されていません。
      </div>
    );

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen text-white">
        <div className="animate-spin rounded-full h-16 w-16 border-t-4 border-b-4 border-green-500 mb-4"></div>
        <p className="text-xl font-anton tracking-widest animate-pulse">
          ANALYZING...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen text-white">
        <div className="bg-red-900/50 border border-red-500 p-8 rounded-xl max-w-2xl text-center">
          <h2 className="text-3xl font-bold mb-4">Error</h2>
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
      <div className="flex justify-between items-center max-w-6xl mx-auto mb-10 border-b border-gray-700 pb-4">
        <h1 className="text-4xl font-anton">Result</h1>
        <Link
          href="/"
          className="text-gray-400 hover:text-white transition underline"
        >
          別のURLをチェックする
        </Link>
      </div>

      <div className="max-w-6xl mx-auto space-y-16 animate-fade-in-up">
        {/* サイト信頼性分析 */}
        <section>
          <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
            <span className="text-blue-400">🛡️</span> サイト信頼性分析
          </h2>
          <div className="bg-black/80 backdrop-blur-md border border-white/20 rounded-2xl overflow-hidden shadow-2xl">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-white/10 text-gray-200 border-b border-gray-600">
                  <th className="p-4 w-1/6">項目</th>
                  <th className="p-4 w-1/3">結果</th>
                  <th className="p-4">説明</th>
                  <th className="p-4 w-24 text-center">スコア</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {data.site_reliability.details.map((row, i) => (
                  <tr key={i} className="hover:bg-white/5 transition">
                    <td className="p-4 font-bold text-gray-300">{row.項目}</td>
                    <td className="p-4 break-all font-mono text-sm">
                      {row.結果}
                    </td>
                    <td className="p-4 text-sm text-gray-300">
                      {row.説明}
                      {/* ↓↓↓ 3. 詳細ボタンを追加 */}
                      <button
                        onClick={() => openModal(row.詳細)}
                        className="ml-2 text-blue-400 hover:text-blue-300 underline text-xs cursor-pointer"
                      >
                        🔍 詳細
                      </button>
                    </td>
                    <td className="p-4 text-center font-bold text-lg">
                      {row.得点}/{row.満点}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot
                className={`border-t-2 ${getEvaluationColor(
                  data.site_reliability.evaluation
                )}`}
              >
                <tr>
                  <td className="p-6 text-xl font-bold">合計スコア</td>
                  <td className="p-6 text-5xl font-anton">
                    {data.site_reliability.score}
                    <span
                      className={`text-lg font-sans ml-1 ${
                        data.site_reliability.evaluation === "注意"
                          ? "text-black/60"
                          : "text-white/70"
                      }`}
                    >
                      / 100
                    </span>
                  </td>
                  <td className="p-6 text-lg font-bold" colSpan={2}>
                    {data.site_reliability.comment}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>

        {/* コンテンツ分析 */}
        <section>
          <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
            <span className="text-pink-400">🧠</span> コンテンツ分析 (AI &
            Search)
          </h2>
          <div className="bg-black/80 backdrop-blur-md border border-white/20 rounded-2xl overflow-hidden shadow-2xl">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-white/10 text-gray-200 border-b border-gray-600">
                  <th className="p-4 w-1/6">チェック項目</th>
                  <th className="p-4 w-1/3">結果</th>
                  <th className="p-4">説明</th>
                  <th className="p-4 w-24 text-center">評価</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-700">
                {data.content_analysis.findings.map((item, i) => (
                  <tr key={i} className="hover:bg-white/5 transition">
                    <td className="p-4 font-bold text-gray-300">
                      {item.check_item}
                    </td>
                    <td className="p-4 break-all font-mono text-sm">
                      {item.result}
                    </td>
                    <td className="p-4 text-sm text-gray-300">
                      {item.description}
                      {/* ↓↓↓ 3. 詳細ボタンを追加 */}
                      <button
                        onClick={() => openModal(item.detail)}
                        className="ml-2 text-blue-400 hover:text-blue-300 underline text-xs cursor-pointer"
                      >
                        🔍 詳細
                      </button>
                    </td>
                    <td className="p-4 text-center font-bold">
                      {item.evaluation}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot
                className={`border-t-2 ${getEvaluationColor(
                  data.content_analysis.overall
                )}`}
              >
                <tr>
                  <td className="p-6 text-xl font-bold">総合評価</td>
                  <td className="p-6 text-5xl font-anton">
                    {data.content_analysis.overall}
                  </td>
                  <td className="p-6 text-lg font-bold" colSpan={2}>
                    {data.content_analysis.comment}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>
      </div>

      {/* ↓↓↓ 4. モーダル本体をここに配置 */}
      <Modal isOpen={isModalOpen} onClose={() => setIsModalOpen(false)}>
        {/* HTMLタグを含んだテキストを表示するためのReactのお作法 */}
        <div dangerouslySetInnerHTML={{ __html: modalContent }} />
      </Modal>
    </div>
  );
}

export default function ResultPage() {
  return (
    <Suspense
      fallback={<div className="text-white text-center mt-20">Loading...</div>}
    >
      <ResultContent />
    </Suspense>
  );
}
