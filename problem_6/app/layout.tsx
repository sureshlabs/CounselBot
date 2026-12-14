import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CounselBot",
  description: "Veridian Legal Hub counsel assistant",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
