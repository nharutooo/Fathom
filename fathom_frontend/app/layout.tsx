import "./globals.css";
import { Anton, Poppins, Noto_Sans_JP } from "next/font/google";
import type { Metadata } from "next";

// 1. フォントをGoogleから読み込む設定
const anton = Anton({
  weight: "400",
  subsets: ["latin"],
  variable: "--font-anton",
});

const poppins = Poppins({
  weight: ["400", "500", "700"],
  subsets: ["latin"],
  variable: "--font-poppins",
});

const notoSansJP = Noto_Sans_JP({
  weight: ["400", "700"],
  subsets: ["latin"],
  variable: "--font-noto-sans-jp",
});

export const metadata: Metadata = {
  title: "Fathom | 真実を見抜くAI分析ツール",
  description:
    "ニュース、画像、動画の真偽をAIが瞬時に判定するマルチモーダル検証ツール。",
  icons: {
    icon: "/favicon.ico",
  },
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      {/* 2. 読み込んだフォントを変数としてbodyにセット */}
      <body
        className={`${anton.variable} ${poppins.variable} ${notoSansJP.variable}`}
      >
        {children}
      </body>
    </html>
  );
}
