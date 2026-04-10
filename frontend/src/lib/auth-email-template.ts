export function buildAuthEmailTemplate({
  name,
  email,
  otp,
  verifyLink,
  purpose,
}: {
  name?: string
  email: string
  otp: string
  verifyLink: string
  purpose: "register" | "password-reset"
}) {
  const isRegistration = purpose === "register"
  const heading = isRegistration ? "Verify Your AskYourDB Account" : "Reset Your AskYourDB Password"
  const eyebrow = isRegistration ? "Account Verification" : "Password Reset"
  const accentText = isRegistration
    ? "Your workspace is almost ready. Confirm your email to unlock AskYourDB."
    : "Use the secure link below to continue your AskYourDB password reset."
  const actionLabel = isRegistration ? "Verify Email" : "Reset Password"
  const supportText = isRegistration
    ? "If you did not create this account, you can safely ignore this email."
    : "If you did not request a password reset, no further action is needed."

  const html = `
    <!DOCTYPE html>
    <html lang="en">
      <body style="margin:0;padding:0;background:#020617;font-family:Segoe UI,Arial,sans-serif;color:#e2e8f0;">
        <div style="background:radial-gradient(circle at top, rgba(34,211,238,0.18), transparent 34%), radial-gradient(circle at bottom right, rgba(59,130,246,0.16), transparent 28%), linear-gradient(135deg, #020617 0%, #0f172a 50%, #111827 100%);padding:32px 16px;">
          <div style="max-width:640px;margin:0 auto;border:1px solid rgba(148,163,184,0.18);background:rgba(15,23,42,0.94);border-radius:28px;overflow:hidden;box-shadow:0 30px 80px rgba(2,6,23,0.5);">
            <div style="padding:28px 32px 12px 32px;border-bottom:1px solid rgba(148,163,184,0.12);">
              <div style="display:inline-block;padding:8px 14px;border-radius:999px;background:rgba(34,211,238,0.1);color:#67e8f9;font-size:12px;letter-spacing:0.16em;text-transform:uppercase;font-weight:700;">${eyebrow}</div>
              <h1 style="margin:18px 0 10px 0;font-size:32px;line-height:1.15;color:#f8fafc;">${heading}</h1>
              <p style="margin:0;color:#94a3b8;font-size:16px;line-height:1.7;">${accentText}</p>
            </div>
            <div style="padding:28px 32px;">
              <p style="margin:0 0 18px 0;color:#cbd5e1;font-size:15px;line-height:1.7;">Hello${name ? ` ${name}` : ""},</p>
              <p style="margin:0 0 24px 0;color:#cbd5e1;font-size:15px;line-height:1.7;">
                We received a ${isRegistration ? "new account verification" : "password reset"} request for <strong style="color:#f8fafc;">${email}</strong>.
              </p>
              <div style="margin:0 0 24px 0;padding:22px;border-radius:24px;background:linear-gradient(135deg, rgba(14,165,233,0.12), rgba(59,130,246,0.08));border:1px solid rgba(56,189,248,0.18);">
                <p style="margin:0 0 10px 0;color:#94a3b8;font-size:12px;letter-spacing:0.14em;text-transform:uppercase;">One-Time Passcode</p>
                <div style="font-size:34px;letter-spacing:0.3em;font-weight:800;color:#f8fafc;">${otp}</div>
                <p style="margin:12px 0 0 0;color:#94a3b8;font-size:13px;line-height:1.6;">This OTP expires in 10 minutes. You can also use the button below for instant verification.</p>
              </div>
              <div style="margin:0 0 24px 0;">
                <a href="${verifyLink}" style="display:inline-block;padding:14px 24px;border-radius:14px;background:linear-gradient(135deg,#22d3ee 0%,#3b82f6 100%);color:#03111f;text-decoration:none;font-weight:800;font-size:15px;">${actionLabel}</a>
              </div>
              <p style="margin:0;color:#94a3b8;font-size:13px;line-height:1.7;">${supportText}</p>
            </div>
            <div style="padding:18px 32px;border-top:1px solid rgba(148,163,184,0.12);background:rgba(2,6,23,0.55);">
              <div style="font-size:18px;font-weight:800;color:#f8fafc;">AskYourDB</div>
              <p style="margin:8px 0 0 0;color:#64748b;font-size:12px;line-height:1.6;">Connect. Ask. Analyze. AI-powered database insights with readable queries.</p>
            </div>
          </div>
        </div>
      </body>
    </html>
  `

  const text = `${heading}

Hello${name ? ` ${name}` : ""},

${accentText}

OTP: ${otp}
Open this secure link: ${verifyLink}

${supportText}

AskYourDB`

  return { html, text, subject: heading }
}
