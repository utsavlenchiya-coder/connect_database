"use client"

import { useEffect, useMemo, useState } from "react"
import { useSearchParams } from "next/navigation"
import { Database, Eye, EyeOff, KeyRound, Lock, Mail, User2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAuthContext } from "@/contexts/AuthContext"
import { useThemeContext } from "@/contexts/ThemeContext"

type AuthMode =
  | "login"
  | "register"
  | "verify-register"
  | "forgot-password"
  | "verify-reset"
  | "reset-password"

const TITLE_MAP: Record<AuthMode, string> = {
  login: "Sign In to AskYourDB",
  register: "Create Your AskYourDB Account",
  "verify-register": "Verify Your Email",
  "forgot-password": "Forgot Your Password?",
  "verify-reset": "Verify Reset OTP",
  "reset-password": "Set a New Password",
}

export function AuthGateCard() {
  const searchParams = useSearchParams()
  const {
    login,
    authLoading,
    requestRegisterOtp,
    verifyRegisterOtp,
    requestPasswordResetOtp,
    verifyPasswordResetOtp,
    resetPassword,
  } = useAuthContext()
  const { theme } = useThemeContext()

  const [mode, setMode] = useState<AuthMode>("login")
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [error, setError] = useState("")
  const [info, setInfo] = useState("")
  const [processedMagicLink, setProcessedMagicLink] = useState("")
  const [pendingEmail, setPendingEmail] = useState("")
  const [otpCode, setOtpCode] = useState("")
  const [resetSessionToken, setResetSessionToken] = useState("")
  const [formData, setFormData] = useState({
    full_name: "",
    email: "",
    password: "",
    confirmPassword: "",
  })

  const title = useMemo(() => TITLE_MAP[mode], [mode])
  const verifyToken = searchParams.get("verify_token")
  const purpose = searchParams.get("purpose")

  useEffect(() => {
    if (!verifyToken || !purpose || processedMagicLink === verifyToken) {
      return
    }

    const processMagicLink = async () => {
      setError("")
      setInfo("Verifying your secure email link...")
      setProcessedMagicLink(verifyToken)

      try {
        if (purpose === "register") {
          await verifyRegisterOtp({ verify_token: verifyToken })
          setInfo("Your email is verified and your account is ready.")
          return
        }

        if (purpose === "password-reset") {
          const response = await verifyPasswordResetOtp({ verify_token: verifyToken })
          setResetSessionToken(response.reset_token)
          setPendingEmail(response.email)
          setFormData((prev) => ({ ...prev, email: response.email }))
          setMode("reset-password")
          setInfo("Email verified. You can now choose a new password.")
        }
      } catch (magicLinkError) {
        setError(magicLinkError instanceof Error ? magicLinkError.message : "Email verification failed")
        setInfo("")
      }
    }

    processMagicLink().catch(() => {
      setError("Email verification failed")
      setInfo("")
    })
  }, [processedMagicLink, purpose, verifyPasswordResetOtp, verifyRegisterOtp, verifyToken])

  const resetFeedback = () => {
    setError("")
    setInfo("")
  }

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    resetFeedback()

    try {
      if (mode === "login") {
        await login({
          email: formData.email,
          password: formData.password,
        })
        return
      }

      if (mode === "register") {
        await requestRegisterOtp({
          full_name: formData.full_name,
          email: formData.email,
          password: formData.password,
          theme_preference: theme,
        })
        setPendingEmail(formData.email)
        setMode("verify-register")
        setInfo("We sent a verification OTP and a one-click verification link to your email.")
        return
      }

      if (mode === "verify-register") {
        await verifyRegisterOtp({
          email: pendingEmail || formData.email,
          otp: otpCode,
        })
        setInfo("Your email is verified and your account is ready.")
        return
      }

      if (mode === "forgot-password") {
        await requestPasswordResetOtp(formData.email)
        setPendingEmail(formData.email)
        setMode("verify-reset")
        setInfo("If the account exists, we sent a reset OTP and a secure reset link to your email.")
        return
      }

      if (mode === "verify-reset") {
        const response = await verifyPasswordResetOtp({
          email: pendingEmail || formData.email,
          otp: otpCode,
        })
        setPendingEmail(response.email)
        setResetSessionToken(response.reset_token)
        setMode("reset-password")
        setInfo("Verification complete. Create your new password.")
        return
      }

      if (mode === "reset-password") {
        if (formData.password !== formData.confirmPassword) {
          throw new Error("Passwords do not match")
        }

        await resetPassword({
          reset_token: resetSessionToken,
          password: formData.password,
        })
        setMode("login")
        setOtpCode("")
        setResetSessionToken("")
        setInfo("Password updated successfully. You can sign in now.")
        setFormData((prev) => ({ ...prev, password: "", confirmPassword: "" }))
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Authentication failed")
    }
  }

  return (
    <section className="glass-effect w-full max-w-md rounded-[28px] border border-white/20 p-6 shadow-2xl dark:border-white/10 dark:bg-slate-950/75 sm:p-8">
      <header className="mb-8 flex items-center gap-4">
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-lg shadow-blue-500/30">
          <Database className="h-6 w-6" />
        </div>
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-blue-600 dark:text-cyan-300">AskYourDB</p>
          <h1 className="text-2xl font-semibold text-slate-900 dark:text-slate-100">{title}</h1>
        </div>
      </header>

      <form onSubmit={handleSubmit} className="space-y-5">
        {(mode === "register") && (
          <div className="space-y-2">
            <Label htmlFor="full_name" className="flex items-center gap-2">
              <User2 className="h-4 w-4" />
              Full Name
            </Label>
            <Input
              id="full_name"
              value={formData.full_name}
              onChange={(event) => setFormData((prev) => ({ ...prev, full_name: event.target.value }))}
              placeholder="Enter your name"
              className="h-12 bg-white/80 dark:bg-slate-900/70"
              required
            />
          </div>
        )}

        {(mode === "login" || mode === "register" || mode === "forgot-password") && (
          <div className="space-y-2">
            <Label htmlFor="email" className="flex items-center gap-2">
              <Mail className="h-4 w-4" />
              Email
            </Label>
            <Input
              id="email"
              type="email"
              value={formData.email}
              onChange={(event) => setFormData((prev) => ({ ...prev, email: event.target.value }))}
              placeholder="you@example.com"
              className="h-12 bg-white/80 dark:bg-slate-900/70"
              required
            />
          </div>
        )}

        {(mode === "verify-register" || mode === "verify-reset") && (
          <>
            <div className="space-y-2">
              <Label htmlFor="pending-email" className="flex items-center gap-2">
                <Mail className="h-4 w-4" />
                Verification Email
              </Label>
              <Input
                id="pending-email"
                value={pendingEmail || formData.email}
                onChange={(event) => {
                  setPendingEmail(event.target.value)
                  setFormData((prev) => ({ ...prev, email: event.target.value }))
                }}
                className="h-12 bg-white/80 dark:bg-slate-900/70"
                required
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="otp" className="flex items-center gap-2">
                <KeyRound className="h-4 w-4" />
                OTP Code
              </Label>
              <Input
                id="otp"
                value={otpCode}
                onChange={(event) => setOtpCode(event.target.value.replace(/\D/g, "").slice(0, 6))}
                placeholder="Enter 6-digit OTP"
                className="h-12 bg-white/80 tracking-[0.35em] dark:bg-slate-900/70"
                inputMode="numeric"
                required
              />
            </div>
          </>
        )}

        {(mode === "login" || mode === "register" || mode === "reset-password") && (
          <div className="space-y-2">
            <Label htmlFor="password" className="flex items-center gap-2">
              <Lock className="h-4 w-4" />
              Password
            </Label>
            <div className="relative">
              <Input
                id="password"
                type={showPassword ? "text" : "password"}
                value={formData.password}
                onChange={(event) => setFormData((prev) => ({ ...prev, password: event.target.value }))}
                placeholder={mode === "reset-password" ? "Create a new password" : "Enter your password"}
                className="h-12 bg-white/80 pr-12 dark:bg-slate-900/70"
                required
                minLength={6}
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 transition hover:text-slate-900 dark:hover:text-white"
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>
        )}

        {mode === "reset-password" && (
          <div className="space-y-2">
            <Label htmlFor="confirmPassword" className="flex items-center gap-2">
              <Lock className="h-4 w-4" />
              Confirm Password
            </Label>
            <div className="relative">
              <Input
                id="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                value={formData.confirmPassword}
                onChange={(event) => setFormData((prev) => ({ ...prev, confirmPassword: event.target.value }))}
                placeholder="Confirm your new password"
                className="h-12 bg-white/80 pr-12 dark:bg-slate-900/70"
                required
                minLength={6}
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword((prev) => !prev)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 transition hover:text-slate-900 dark:hover:text-white"
                aria-label={showConfirmPassword ? "Hide password" : "Show password"}
              >
                {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>
        )}

        {info ? (
          <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-700 dark:border-cyan-500/20 dark:bg-cyan-500/10 dark:text-cyan-200">
            {info}
          </div>
        ) : null}

        {error ? (
          <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        ) : null}

        <Button
          type="submit"
          variant="gradient"
          size="lg"
          disabled={authLoading}
          className="h-12 w-full rounded-xl bg-blue-600 text-base font-semibold hover:bg-blue-700 dark:bg-cyan-500 dark:text-slate-950 dark:hover:bg-cyan-400"
        >
          {authLoading
            ? "Please wait..."
            : mode === "login"
              ? "Continue to AskYourDB Setup"
              : mode === "register"
                ? "Send Verification Email"
                : mode === "verify-register"
                  ? "Verify and Create Account"
                  : mode === "forgot-password"
                    ? "Send Reset OTP"
                    : mode === "verify-reset"
                      ? "Verify Reset OTP"
                      : "Save New Password"}
        </Button>
      </form>

      {mode === "login" && (
        <div className="mt-4 text-right">
          <button
            type="button"
            onClick={() => {
              resetFeedback()
              setMode("forgot-password")
            }}
            className="text-sm font-semibold text-blue-600 transition hover:text-blue-700 dark:text-cyan-300"
          >
            Forgot password?
          </button>
        </div>
      )}

      <div className="mt-6 flex items-center justify-between rounded-2xl border border-white/20 bg-white/50 px-4 py-3 text-sm dark:border-white/10 dark:bg-slate-900/50">
        <span className="text-slate-600 dark:text-slate-300">
          {mode === "login" ? "Need an account?" : mode === "register" ? "Already registered?" : "Back to access"}
        </span>
        <button
          type="button"
          onClick={() => {
            resetFeedback()
            setOtpCode("")
            setResetSessionToken("")
            setMode((prev) => {
              if (prev === "login") return "register"
              if (prev === "register") return "login"
              return "login"
            })
          }}
          className="font-semibold text-blue-600 transition hover:text-blue-700 dark:text-blue-300"
        >
          {mode === "login" ? "Create one" : mode === "register" ? "Sign in" : "Return to login"}
        </button>
      </div>
    </section>
  )
}
