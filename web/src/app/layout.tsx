import type { Metadata } from "next";
import { Inter, Outfit } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });
const outfit = Outfit({ subsets: ["latin"], variable: "--font-outfit" });

export const metadata: Metadata = {
  title: "Air Canvas Pro | Design in 3D Space",
  description: "Industry-leading hand tracking, hyper-neon aesthetics, and AI-powered shape snapping. Transform your space into a canvas.",
  openGraph: {
    title: "Air Canvas Pro",
    description: "Design in 3D Space with your hands.",
    images: ["/logo.png"],
  }
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="scroll-smooth">
      <body className={`${inter.variable} ${outfit.variable} font-inter`}>
        {children}
      </body>
    </html>
  );
}
