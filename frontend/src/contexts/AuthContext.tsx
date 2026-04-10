"use client"

import React, { createContext, useContext, useEffect, useMemo, useState } from "react"

import { API_CONFIG } from "@/config/api"
import { useThemeContext } from "@/contexts/ThemeContext"
import type {
  AuthUser,
  ThemeMode,
  UserAuthResponse,
  UserOtpDeliveryResponse,
  UserPasswordResetVerificationResponse,
} from "@/types"

interface AuthPayload {
  email: string
  password: string
  full_name?: string
  theme_preference?: ThemeMode
}

interface ProfilePayload {
  email?: string
  full_name?: string
  password?: string
  theme_preference?: ThemeMode
}

interface AuthContextType {
  user: AuthUser | null
  accessToken: string | null
  isAuthenticated: boolean
  initialized: boolean
  authLoading: boolean
  login: (payload: AuthPayload) => Promise<void>
  register: (payload: AuthPayload) => Promise<void>
  requestRegisterOtp: (payload: AuthPayload) => Promise<UserOtpDeliveryResponse>
  verifyRegisterOtp: (payload: { email?: string; otp?: string; verify_token?: string }) => Promise<void>
  requestPasswordResetOtp: (email: string) => Promise<UserOtpDeliveryResponse>
  verifyPasswordResetOtp: (payload: { email?: string; otp?: string; verify_token?: string }) => Promise<UserPasswordResetVerificationResponse>
  resetPassword: (payload: { reset_token: string; password: string }) => Promise<void>
  logout: () => void
  updateProfile: (payload: ProfilePayload) => Promise<AuthUser>
  refreshProfile: () => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

const ACCESS_TOKEN_KEY = "queryverse-auth-token"
const REFRESH_TOKEN_KEY = "queryverse-refresh-token"
const USER_KEY = "queryverse-user"
const THEME_KEY = "queryverse-theme"

function persistSession(data: UserAuthResponse) {
  localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token)
  localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh_token)
  localStorage.setItem(USER_KEY, JSON.stringify(data.user))
}

function clearSession() {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [accessToken, setAccessToken] = useState<string | null>(null)
  const [initialized, setInitialized] = useState(false)
  const [authLoading, setAuthLoading] = useState(false)
  const { setTheme } = useThemeContext()

  useEffect(() => {
    try {
      const storedUser = localStorage.getItem(USER_KEY)
      const storedAccessToken = localStorage.getItem(ACCESS_TOKEN_KEY)

      if (storedUser && storedAccessToken) {
        const parsedUser = JSON.parse(storedUser) as AuthUser
        const storedTheme = localStorage.getItem(THEME_KEY) as ThemeMode | null
        setUser(parsedUser)
        setAccessToken(storedAccessToken)
        setTheme(
          storedTheme === "light" || storedTheme === "dark"
            ? storedTheme
            : parsedUser.theme_preference ?? "light"
        )
      }
    } catch {
      clearSession()
    } finally {
      setInitialized(true)
    }
  }, [setTheme])

  const applyAuthResponse = (data: UserAuthResponse) => {
    persistSession(data)
    setUser(data.user)
    setAccessToken(data.access_token)
    setTheme(data.user.theme_preference ?? "light")
  }

  const authenticate = async (endpoint: string, payload: AuthPayload) => {
    setAuthLoading(true)
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.data?.error ||
          data.message ||
          "Authentication failed"
        )
      }

      applyAuthResponse(data as UserAuthResponse)
    } finally {
      setAuthLoading(false)
    }
  }

  const parseError = (data: any, fallback: string) =>
    data?.detail || data?.data?.error || data?.message || fallback

  const login = async (payload: AuthPayload) => {
    await authenticate(API_CONFIG.ENDPOINTS.AUTH.LOGIN, payload)
  }

  const register = async (payload: AuthPayload) => {
    await authenticate(API_CONFIG.ENDPOINTS.AUTH.REGISTER, payload)
  }

  const requestRegisterOtp = async (payload: AuthPayload) => {
    setAuthLoading(true)
    try {
      const response = await fetch("/api/auth/send-otp/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: payload.email,
          full_name: payload.full_name,
          password: payload.password,
          theme_preference: payload.theme_preference,
        }),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(parseError(data, "Failed to send verification email"))
      }

      return data as UserOtpDeliveryResponse
    } finally {
      setAuthLoading(false)
    }
  }

  const verifyRegisterOtp = async (payload: { email?: string; otp?: string; verify_token?: string }) => {
    setAuthLoading(true)
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.REGISTER_VERIFY}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(parseError(data, "Failed to verify registration"))
      }

      applyAuthResponse(data as UserAuthResponse)
    } finally {
      setAuthLoading(false)
    }
  }

  const requestPasswordResetOtp = async (email: string) => {
    setAuthLoading(true)
    try {
      const response = await fetch("/api/auth/send-otp/password-reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(parseError(data, "Failed to send reset email"))
      }

      return data as UserOtpDeliveryResponse
    } finally {
      setAuthLoading(false)
    }
  }

  const verifyPasswordResetOtp = async (payload: { email?: string; otp?: string; verify_token?: string }) => {
    setAuthLoading(true)
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.PASSWORD_RESET_VERIFY}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(parseError(data, "Failed to verify reset request"))
      }

      return data as UserPasswordResetVerificationResponse
    } finally {
      setAuthLoading(false)
    }
  }

  const resetPassword = async (payload: { reset_token: string; password: string }) => {
    setAuthLoading(true)
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.PASSWORD_RESET_CONFIRM}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(parseError(data, "Failed to reset password"))
      }
    } finally {
      setAuthLoading(false)
    }
  }

  const logout = () => {
    clearSession()
    setUser(null)
    setAccessToken(null)
  }

  const refreshProfile = async () => {
    if (!accessToken) return

    const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.ME}`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    })

    const data = await response.json()
    if (!response.ok) {
      throw new Error(
        data.detail ||
        data.data?.error ||
        data.message ||
        "Failed to load profile"
      )
    }

    const nextUser = data as AuthUser
    setUser(nextUser)
    localStorage.setItem(USER_KEY, JSON.stringify(nextUser))
    setTheme(nextUser.theme_preference ?? "light")
  }

  const updateProfile = async (payload: ProfilePayload) => {
    if (!accessToken) {
      throw new Error("You need to sign in again")
    }

    setAuthLoading(true)
    try {
      const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.AUTH.PROFILE}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${accessToken}`,
        },
        body: JSON.stringify(payload),
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(
          data.detail ||
          data.data?.error ||
          data.message ||
          "Failed to update profile"
        )
      }

      const nextUser = data as AuthUser
      setUser(nextUser)
      localStorage.setItem(USER_KEY, JSON.stringify(nextUser))
      setTheme(nextUser.theme_preference ?? "light")
      return nextUser
    } finally {
      setAuthLoading(false)
    }
  }

  const value = useMemo(
    () => ({
      user,
      accessToken,
      isAuthenticated: Boolean(user && accessToken),
      initialized,
      authLoading,
      login,
      register,
      requestRegisterOtp,
      verifyRegisterOtp,
      requestPasswordResetOtp,
      verifyPasswordResetOtp,
      resetPassword,
      logout,
      updateProfile,
      refreshProfile,
    }),
    [user, accessToken, initialized, authLoading]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuthContext() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error("useAuthContext must be used within an AuthProvider")
  }
  return context
}
