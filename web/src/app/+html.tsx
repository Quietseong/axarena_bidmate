import { ScrollViewStyleReset } from "expo-router/html";
import { type PropsWithChildren } from "react";

/**
 * 웹 전용 루트 HTML (네이티브에는 영향 없음).
 * - Google Fonts: Hanken Grotesk(headline/body) + Geist(label/code) — 웹 우선 폰트 로드
 * - 다크 캔버스 배경(#0F0F14)을 기본 body 배경으로 고정
 */
export default function Root({ children }: PropsWithChildren) {
  return (
    <html lang="ko">
      <head>
        <meta charSet="utf-8" />
        <meta httpEquiv="X-UA-Compatible" content="IE=edge" />
        <meta
          name="viewport"
          content="width=device-width, initial-scale=1, shrink-to-fit=no"
        />

        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@400;500;600;700&family=Geist:wght@400;500&family=Noto+Sans+KR:wght@400;500;700&display=swap"
          rel="stylesheet"
        />

        <ScrollViewStyleReset />
        <style
          dangerouslySetInnerHTML={{
            __html: `html,body,#root{height:100%}body{background-color:#0f0f14}`,
          }}
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
