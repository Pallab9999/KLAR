import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Klar — Organizational Intelligence",
  description: "AI-powered process mining and bottleneck detection for European SMEs. GDPR & EU AI Act compliant.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased">{children}</body>
    </html>
  );
}
