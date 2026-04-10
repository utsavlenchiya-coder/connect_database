import { NextRequest, NextResponse } from "next/server"
import nodemailer from "nodemailer"

import { buildAuthEmailTemplate } from "@/lib/auth-email-template"

const BACKEND_API_URL = process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
const APP_URL = process.env.NEXT_PUBLIC_APP_URL || process.env.APP_URL || "http://localhost:3000"
const SMTP_USER = process.env.SMTP_USER || "utsav.netpairinfotech@gmail.com"
const SMTP_PASS = (process.env.SMTP_PASS || "inil azlb gyoo kqkl").trim()

function getBackendEndpoint(purpose: string) {
  if (purpose === "register") {
    return "/api/v1/auth/register/request-otp"
  }
  if (purpose === "password-reset") {
    return "/api/v1/auth/password-reset/request-otp"
  }
  return null
}

export async function POST(request: NextRequest, { params }: { params: { purpose: string } }) {
  const endpoint = getBackendEndpoint(params.purpose)
  if (!endpoint) {
    return NextResponse.json({ message: "Unsupported OTP purpose" }, { status: 400 })
  }

  try {
    const body = await request.json()
    const response = await fetch(`${BACKEND_API_URL}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })

    const payload = await response.json()
    if (!response.ok) {
      return NextResponse.json(
        { message: payload?.detail || payload?.message || "Failed to prepare verification email" },
        { status: response.status }
      )
    }

    if (!payload.send_email || !payload.verify_token) {
      return NextResponse.json({
        email: payload.email,
        purpose: payload.purpose,
        expires_at: payload.expires_at,
        send_email: payload.send_email,
      })
    }

    const verifyLink = `${APP_URL}/login?verify_token=${encodeURIComponent(payload.verify_token)}&purpose=${encodeURIComponent(params.purpose)}`
    const otp = payload.otp || "------"

    const transporter = nodemailer.createTransport({
      service: "gmail",
      auth: {
        user: SMTP_USER,
        pass: SMTP_PASS,
      },
    })

    const template = buildAuthEmailTemplate({
      name: body.full_name,
      email: payload.email,
      otp,
      verifyLink,
      purpose: params.purpose as "register" | "password-reset",
    })

    await transporter.sendMail({
      from: `"AskYourDB" <${SMTP_USER}>`,
      to: payload.email,
      subject: template.subject,
      html: template.html,
      text: template.text,
    })

    return NextResponse.json({
      email: payload.email,
      purpose: payload.purpose,
      expires_at: payload.expires_at,
      send_email: payload.send_email,
    })
  } catch (error) {
    return NextResponse.json(
      { message: error instanceof Error ? error.message : "Failed to send OTP email" },
      { status: 500 }
    )
  }
}
