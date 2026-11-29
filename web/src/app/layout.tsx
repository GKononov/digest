import type { Metadata } from "next";
import { Fraunces, Manrope } from "next/font/google";
import "./globals.css";

const display = Fraunces({
  subsets: ["latin", "latin-ext"],
  variable: "--font-display-loaded",
});

const body = Manrope({
  subsets: ["latin", "latin-ext"],
  variable: "--font-body-loaded",
});

export const metadata: Metadata = {
  title: "Agent Watch",
  description: "Dashboard for coding-agent sessions, blockers, and improvement backlog",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru">
      <body
        className={`${display.variable} ${body.variable}`}
        style={
          {
            ["--font-display" as string]: "var(--font-display-loaded), Georgia, serif",
            ["--font-body" as string]: "var(--font-body-loaded), Segoe UI, sans-serif",
          } as React.CSSProperties
        }
      >
        {children}
      </body>
    </html>
  );
}
