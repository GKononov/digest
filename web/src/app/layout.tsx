import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agent Watch Todoist Sync",
  description: "Sync product improvement backlog into Todoist",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, background: "#fafafa", color: "#111" }}>{children}</body>
    </html>
  );
}
