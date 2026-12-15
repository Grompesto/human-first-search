import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

import I18nProvider from "@/i18n/I18nProvider";
import { PreferencesProvider } from "@/features/settings/context/PreferencesContext";

const geistSans = Geist({
    variable: "--font-geist-sans",
    subsets: ["latin"],
});

const geistMono = Geist_Mono({
    variable: "--font-geist-mono",
    subsets: ["latin"],
});

export const metadata: Metadata = {
    title: "Garden Search",
    description: "Discover the natural web.",
};

export default function RootLayout({
    children,
}: LayoutProps<"/">) {
    return (
        <html
            lang="en"
            className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
            suppressHydrationWarning
        >
            <body className="min-h-full flex flex-col">
                <I18nProvider>
                    <PreferencesProvider>
                        {children}
                    </PreferencesProvider>
                </I18nProvider>
            </body>
        </html>
    );
}