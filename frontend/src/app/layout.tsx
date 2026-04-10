import type { Metadata } from "next"
import { Poppins } from "next/font/google"
import "./globals.css"
import { AuthProvider } from "@/contexts/AuthContext"
import { DatabaseConnectionProvider } from "@/contexts/DatabaseConnectionContext"
import { ModelConfigurationProvider } from "@/contexts/ModelConfigurationContext"
import { ThemeProvider } from "@/contexts/ThemeContext"

const poppins = Poppins({
  variable: "--font-poppins",
  subsets: ["latin"],
  weight: ["100", "200", "300", "400", "500", "600", "700", "800", "900"],
})

export const metadata: Metadata = {
  metadataBase: new URL("https://askyourdb.ai"),
  title: {
    default: "AskYourDB | AI Database Querying and Connection Workspace",
    template: "%s | AskYourDB",
  },
  description: "AskYourDB is an AI-powered database workspace for secure authentication, database connections, schema exploration, query generation, and chat-based data analysis.",
  applicationName: "AskYourDB",
  keywords: ["AskYourDB", "AI database assistant", "database connection", "SQL query generator", "schema explorer", "PostgreSQL", "MySQL", "Neo4j", "Elasticsearch"],
  authors: [{ name: "AskYourDB Team" }],
  robots: "index, follow",
  icons: {
    icon: "/favicon.ico",
    shortcut: "/favicon.png",
    apple: "/favicon.png",
  },
  openGraph: {
    title: "AskYourDB | AI Database Querying and Connection Workspace",
    description: "Connect your database, explore schema, generate queries, and review chat history in one AI-powered AskYourDB workspace.",
    type: "website",
    locale: "en_US",
    siteName: "AskYourDB",
  },
  twitter: {
    card: "summary_large_image",
    title: "AskYourDB | AI Database Querying and Connection Workspace",
    description: "Secure database connection, AI-assisted querying, schema exploration, and user-specific history with AskYourDB.",
  },
}

export const viewport = {
  width: "device-width",
  initialScale: 1,
}

/**
 * Root Layout Component
 * 
 * Provides the main layout structure for the application including:
 * - Font configuration (Poppins)
 * - Global CSS styles
 * - Metadata for SEO and social sharing
 * - Responsive viewport settings
 * - Production-ready configuration
 */
export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="icon" href="/favicon.ico" type="image/x-icon" />
        <link rel="icon" href="/favicon.png" type="image/png" />
        <link rel="apple-touch-icon" href="/favicon.png" />
        <meta name="theme-color" content="#3b82f6" />
      </head>
      <body
        className={`${poppins.variable} antialiased`}
      >
        <ThemeProvider>
          <AuthProvider>
            <ModelConfigurationProvider>
              <DatabaseConnectionProvider>
                {children}
              </DatabaseConnectionProvider>
            </ModelConfigurationProvider>
          </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  )
}
