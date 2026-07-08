import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "VoyagerAI — AI Travel Planner",
  description: "Multi-agent AI-powered travel planning platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
