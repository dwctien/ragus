import type { Metadata } from "next";
import { cookies } from "next/headers";
import "./globals.css";

export const metadata: Metadata = {
  title: "RAGUS",
  description: "Vietnamese university-policy RAG QA system",
};

const themeScript = `
(function () {
  try {
    var localTheme = window.localStorage.getItem("ragus-theme");
    var cookieTheme = document.cookie
      .split("; ")
      .find(function (cookie) { return cookie.indexOf("ragus-theme=") === 0; });
    var theme = localTheme === "dark" || cookieTheme === "ragus-theme=dark" ? "dark" : "light";
    document.documentElement.dataset.theme = theme;
    document.documentElement.style.colorScheme = theme;
  } catch (_) {}
})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const theme = cookies().get("ragus-theme")?.value === "dark" ? "dark" : "light";

  return (
    <html lang="vi" data-theme={theme} style={{ colorScheme: theme }} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
