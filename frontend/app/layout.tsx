import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Video Clipper - 動画の面白い切り抜きを自動生成",
  description:
    "YouTubeの長尺動画から、AIが「面白い」ポイントを検出して自動で切り抜き動画を生成します。",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja" className="dark">
      <body className="min-h-screen bg-background font-sans antialiased">
        <header className="border-b border-border">
          <div className="mx-auto flex h-14 max-w-4xl items-center px-4">
            <a href="/" className="flex items-center gap-2">
              <svg
                width="24"
                height="24"
                viewBox="0 0 24 24"
                fill="none"
                className="text-primary"
              >
                <rect
                  x="2"
                  y="4"
                  width="20"
                  height="16"
                  rx="3"
                  stroke="currentColor"
                  strokeWidth="2"
                />
                <path d="M10 9l5 3-5 3V9z" fill="currentColor" />
              </svg>
              <span className="text-lg font-bold">AI Video Clipper</span>
            </a>
          </div>
        </header>
        <main className="mx-auto max-w-4xl px-4 py-8">{children}</main>
      </body>
    </html>
  );
}
