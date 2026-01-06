import "./globals.css";
import { Anton, Poppins, Noto_Sans_JP } from "next/font/google";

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

export const metadata = {
  title: "Fathom - Web Reliability Analyzer",
  description: "Analyze the reliability of any website with AI.",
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
