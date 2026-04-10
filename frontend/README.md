# Database Connection Validator - Frontend

> **Next.js 14 + React 18 Production UI with Glass Morphism Design & Enterprise Accessibility**

[![Next.js](https://img.shields.io/badge/Next.js-14.2.0-black?logo=next.js)](https://nextjs.org)
[![React](https://img.shields.io/badge/React-18.2.0-61DAFB?logo=react)](https://reactjs.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0-3178C6?logo=typescript)](https://www.typescriptlang.org)
[![Tailwind](https://img.shields.io/badge/Tailwind-3.4.18-38B2AC?logo=tailwind-css)](https://tailwindcss.com)
[![Accessibility](https://img.shields.io/badge/WCAG-2.1%20Level%20AA-green)](https://www.w3.org/WAI/WCAG21/quickref/)

A production-ready, enterprise-grade database connection interface featuring cutting-edge UI/UX design patterns, full accessibility compliance, and modern React architecture. Built for scale, performance, and user experience.

---

## 🎯 **Key Features**

### **🎨 Modern UI/UX Design**
- **Glass Morphism**: Premium aesthetic with backdrop blur, semi-transparent surfaces, and layered depth
- **Micro-interactions**: Smooth transitions, hover effects, and feedback animations
- **Responsive Design**: Mobile-first approach with breakpoint-optimized layouts
- **Dark Mode**: Seamless theme switching with persistent user preferences
- **Visual Feedback**: Loading states, success/error indicators, progress animations
- **Relationship Visualization**: Interactive graph visualization for database relationships (Neo4j, PostgreSQL, MySQL)
- **Intent-Based UI**: Dynamic interface that adapts based on user intent (query execution, relationship explanation, schema info)

### **♿ Enterprise Accessibility**
- **WCAG 2.1 Level AA**: Full compliance with web accessibility standards
- **Screen Reader Support**: Comprehensive ARIA labels, roles, and live regions
- **Keyboard Navigation**: Complete keyboard control with logical tab order
- **Focus Management**: Visible focus indicators and focus trapping
- **Color Contrast**: High contrast ratios (4.5:1+ for text)
- **Motion Control**: Respects `prefers-reduced-motion` user settings

### **🔒 Security & Validation**
- **Real-time Validation**: Instant feedback with Zod schema validation
- **Type Safety**: End-to-end TypeScript for compile-time error prevention
- **Secure Input**: Password masking, XSS prevention, sanitized inputs
- **Environment Variables**: Secure API configuration management
- **HTTPS Ready**: Production-hardened for SSL/TLS deployment

### **⚡ Performance Optimized**
- **Code Splitting**: Automatic chunk splitting with Next.js
- **Image Optimization**: Next.js Image component with lazy loading
- **Bundle Analysis**: Tree shaking and dead code elimination
- **Caching Strategies**: Aggressive caching with SWR/React Query patterns
- **Fast Refresh**: Sub-second hot reload in development

### **🧪 Production Ready**
- **TypeScript**: 100% type coverage with strict mode
- **Testing**: Jest + React Testing Library (unit & integration)
- **Linting**: ESLint + Prettier for code consistency
- **CI/CD Ready**: GitHub Actions, Vercel, Docker deployment configs
- **Error Boundaries**: Graceful error handling and recovery

---

## 🛠️ **Technology Stack**

### **Core Framework**
| Technology | Version | Purpose |
|------------|---------|---------|
| **Next.js** | 14.2.0 | React framework with App Router, SSR, SSG |
| **React** | 18.2.0 | UI library with hooks, context, suspense |
| **TypeScript** | 5.0+ | Type-safe JavaScript with strict mode |

### **Styling & UI**
| Technology | Version | Purpose |
|------------|---------|---------|
| **Tailwind CSS** | 3.4.18 | Utility-first CSS framework |
| **Radix UI** | 1.x | Headless UI components (accessible by default) |
| **shadcn/ui** | - | Reusable components built with Radix UI and Tailwind CSS |
| **Lucide React** | 0.454.0 | Icon library (1000+ icons) |
| **CVA** | 0.7.1 | Class Variance Authority for component variants |
| **Tailwind Merge** | 3.3.1 | Intelligent Tailwind class merging |
| **Geist Font** | 1.3.1 | Modern typography (Vercel's design system) |
| **Sonner** | 1.7.4 | Toast notification library |
| **CMDK** | 1.0.4 | Command menu component |
| **Date-fns** | 4.1.0 | Modern date utility library |

### **Forms & Validation**
| Technology | Version | Purpose |
|------------|---------|---------|
| **React Hook Form** | 7.60.0 | Performant form state management |
| **Zod** | 3.25.67 | TypeScript-first schema validation |
| **@hookform/resolvers** | 3.10.0 | Zod integration for React Hook Form |

### **Data Visualization**
| Technology | Version | Purpose |
|------------|---------|---------|
| **Recharts** | 2.15.4 | Composable charting library |
| **React Force Graph** | 1.29.0 | Interactive network graphs (Neo4j) |
| **Vis Network** | 10.0.2 | Network visualization library |
| **Neovis.js** | 2.1.0 | Neo4j graph visualization |

### **State Management**
| Technology | Version | Purpose |
|------------|---------|---------|
| **React Context** | Built-in | Global state (database connection) |
| **Custom Hooks** | - | Reusable stateful logic |

### **Developer Experience**
| Technology | Version | Purpose |
|------------|---------|---------|
| **ESLint** | 8.57.0 | Code linting and best practices |
| **Prettier** | 3.2.5 | Code formatting |
| **Jest** | 29.7.0 | Testing framework |
| **React Testing Library** | - | Component testing utilities |
| **PostCSS** | 8.5+ | CSS transformations |

### **Deployment & Analytics**
| Technology | Version | Purpose |
|------------|---------|---------|
| **Vercel Analytics** | 1.3.1 | Real user monitoring |
| **Next Themes** | 0.4.6 | Dark mode support |

### **CI/CD & Quality Gates**
- Jenkins pipeline (`Jenkinsfile` at repo root) runs lint, type-check, tests, and publishes coverage.
- SonarQube analysis configured via `sonar-project.properties` in the root.
- Fails build on lint errors or coverage below the configured threshold.

### **Why These Choices?**

#### **Next.js 14 over Create React App**
- ✅ Built-in SSR/SSG for better SEO and performance
- ✅ File-based routing (simpler than React Router)
- ✅ API routes for BFF (Backend for Frontend) patterns
- ✅ Automatic code splitting
- ✅ Image optimization out of the box
- ✅ Excellent developer experience

#### **Tailwind CSS over CSS-in-JS**
- ✅ No runtime cost (CSS-in-JS adds ~10-30KB + runtime overhead)
- ✅ Faster development with utility classes
- ✅ Consistent design system built-in
- ✅ Automatic purging of unused CSS
- ✅ Better performance (no JS needed for styles)

#### **Radix UI over Material-UI / Ant Design**
- ✅ Headless (unstyled) = full design control
- ✅ Accessibility built-in (WCAG 2.1 AA)
- ✅ Smaller bundle size (tree-shakeable)
- ✅ No opinionated styling to override
- ✅ Composable primitives

#### **React Hook Form over Formik**
- ✅ 3x better performance (fewer re-renders)
- ✅ Smaller bundle size (~9KB vs ~33KB)
- ✅ Better TypeScript support
- ✅ Native HTML validation support
- ✅ Modern hooks-based API

#### **Zod over Yup**
- ✅ TypeScript-first (infer types from schema)
- ✅ Better type inference
- ✅ Composable and extensible
- ✅ Smaller bundle (tree-shakeable)
- ✅ Server + client validation

---

## 🚀 **Quick Start**

### **Prerequisites**

- **Node.js**: 18.0.0 or higher (18.17+ recommended)
- **npm**: 8.0.0 or higher (9.0+ recommended)
- **Backend API**: Running on `http://localhost:8000` (see [backend README](../backend/README.md))

### **Installation**

#### **Option A: Using Quick Start Script (Recommended)**

From the project root directory:

```bash
# Make script executable
chmod +x run-frontend.sh

# Run the script
./run-frontend.sh
```

The script will automatically:
- ✅ Check Node.js version (requires 18+)
- ✅ Install all dependencies
- ✅ Create `.env.local` file if missing
- ✅ Start the Next.js development server

**Frontend will be available at**: `http://localhost:3000`

#### **Option B: Manual Setup**

##### **1. Navigate to Frontend Directory**
```bash
cd frontend
```

##### **2. Install Dependencies**
```bash
# Install all packages
npm install

# Or use yarn
yarn install

# Or use pnpm (faster)
pnpm install
```

**Note**: First install may take 2-3 minutes. Subsequent installs are cached.

##### **3. Configure Environment Variables**

The application will use default values if `.env.local` is not present. 

**Quick Setup:**
```bash
# Copy the example file (contains placeholders, not real secrets)
cp .env.example .env.local

# Edit with your values (set NEXT_PUBLIC_API_URL, analytics IDs, etc.)
nano .env.local  # or use your preferred editor
```

**Minimum Required Configuration:**
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**Complete Environment Variables:**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `NEXT_PUBLIC_API_URL` | Backend API base URL | `http://localhost:8000` | **Yes** |
| `NEXT_PUBLIC_APP_NAME` | Application name | `Database Connection Validator` | No |
| `NEXT_PUBLIC_APP_VERSION` | App version | `1.0.0` | No |
| `NEXT_PUBLIC_ENVIRONMENT` | Environment mode | `development` | No |
| `NEXT_PUBLIC_ENABLE_ANALYTICS` | Enable analytics | `false` | No |
| `NEXT_PUBLIC_GA_ID` | Google Analytics ID | - | For analytics |
| `NEXT_PUBLIC_SENTRY_DSN` | Sentry DSN for error tracking | - | For error tracking |

**Production `.env.local`:**
```bash
NEXT_PUBLIC_API_URL=https://api.your-domain.com
NEXT_PUBLIC_ENVIRONMENT=production
NEXT_PUBLIC_ENABLE_ANALYTICS=true
NEXT_PUBLIC_GA_ID=G-XXXXXXXXXX
```

**🌐 Need to Change Backend Domain?**

If your backend is running on a different machine or port:

```bash
# Create .env.local with your backend URL
echo "NEXT_PUBLIC_API_URL=http://192.168.1.100:8000" > .env.local

# Or edit manually
nano .env.local
```

**Common scenarios:**
- Same machine: `http://localhost:8000`
- Local network: `http://192.168.1.100:8000`
- Remote server: `http://dev.company.com:8000`
- HTTPS: `https://api.company.com`

📖 **Detailed guide**: See `QUICK_DOMAIN_CHANGE.md` or `FRONTEND_DEV_DOMAIN_SETUP.md` (in parent directory)

##### **4. Start Development Server**
```bash
# Start dev server (with hot reload)
npm run dev

# Start on specific port
npm run dev -- -p 3001

# Start with turbopack (faster, experimental)
npm run dev -- --turbo
```

##### **5. Verify Installation**
```bash
# Open in browser
open http://localhost:3000  # Mac
xdg-open http://localhost:3000  # Linux
start http://localhost:3000  # Windows

# Or use curl to check
curl http://localhost:3000
```

**Expected Output:**
- ✅ Browser opens to database connection form
- ✅ No console errors
- ✅ Fast refresh working (edit a file and see instant updates)
- ✅ Backend API connection successful

### **Build for Production**

```bash
# Create optimized production build
npm run build

# Start production server
npm start

# Or combine both
npm run build && npm start
```

**Production Build Output:**
```
Page                              Size     First Load JS
┌ ○ /                            5.2 kB          87 kB
├ ○ /dashboard                  8.1 kB          90 kB
├ ○ /query-generator            6.7 kB          89 kB
└ λ /api/health                 0 B             0 B

○  (Static)  Automatically rendered as static HTML
λ  (Server)  Server-side rendered on demand
```

---

## 📄 **Application Pages**

### **1. Home Page** (`/`)
**Database Connection Interface**

Primary entry point for establishing database connections.

**Features:**
- Multi-database type selection (PostgreSQL, MySQL, SQLite, Neo4j, Elasticsearch)
- Form validation with real-time feedback
- SSL/TLS configuration
- Connection timeout settings
- Password visibility toggle
- Connection history (local storage)
- SQLite file upload support

**User Flow:**
1. Select database type
2. Enter connection details
3. Test connection
4. On success → redirect to dashboard
5. On error → display detailed error message

### **2. Model Configuration** (`/model-config`)
**AI Model Configuration Interface**

Configure AI models (Gemini, Groq, OpenAI) for query generation without environment variables.

**Features:**
- **Multi-Provider Support**: Configure Google Gemini, Groq, and OpenAI
- **Model Selection**: Choose from available models for each provider
- **Parameter Configuration**: Set temperature, max tokens, and other model parameters
- **Form-Based Configuration**: User-friendly interface for model settings
- **Persistent Storage**: Settings stored in React Context
- **Real-time Validation**: Instant feedback on configuration inputs
- **Provider Switching**: Easy switching between AI providers

**Supported Models:**
- **Google Gemini**: `gemini-2.0-flash-exp`, `gemini-pro`, etc.
- **Groq**: `llama-4-maverick-17b`, `llama-3.1-70b-versatile`, etc.
- **OpenAI**: `gpt-4`, `gpt-3.5-turbo`, etc.

**User Flow:**
1. Navigate to `/model-config` after database connection
2. Select AI provider (Gemini, Groq, or OpenAI)
3. Enter API key for selected provider
4. Configure model parameters (temperature, max tokens)
5. Save configuration
6. Settings are used for all subsequent query generation requests

**Note**: Model configuration is now the preferred method. Environment variables are deprecated and only used as fallback.

### **3. Dashboard** (`/dashboard`)
**Database Management & Table Browsing**

Comprehensive database exploration interface.

**Features:**
- Table list with search/filter
- Schema visualization
- Table data preview with pagination
- Column information (type, nullable, constraints)
- Foreign key relationships
- Row count and table size
- Export data (CSV, JSON)
- Quick query execution

**User Flow:**
1. View all tables
2. Select table → view schema
3. Browse data with pagination
4. Execute quick queries
5. Download results

### **4. Query Generator** (`/query-generator`)
**AI-Powered Natural Language Query Interface with Intelligent Intent Detection**

Convert plain English questions to SQL queries with automatic intent classification and relationship visualization.

**Features:**
- Natural language input
- **Intelligent Intent Detection**: Automatically routes queries based on user intent
- **Relationship Visualization**: Interactive diagrams showing table relationships and foreign keys
- AI-powered SQL generation (Gemini/Groq)
- Query explanation in plain English
- Syntax highlighting
- Query history
- One-click execution
- Result visualization (tables, charts)
- Query optimization suggestions

**User Flow:**
1. Enter natural language question
2. System detects intent (query execution, relationship explanation, or schema info)
3. For relationship queries: View interactive relationship diagram
4. For query execution: AI generates SQL query
5. Review query and explanation
6. Execute query (if applicable)
7. View results or relationship visualization
8. Save to history

**Intent-Based Features:**
- **Query Execution**: Standard SQL generation and execution
- **Relationship Explanation**: Interactive graph showing table connections
- **Schema Information**: Database structure overview

---

## 🏗️ **Project Structure**

```
frontend/
├── src/
│   ├── app/                          # Next.js App Router
│   │   ├── layout.tsx                # Root layout (global providers)
│   │   ├── page.tsx                  # Home page (connection form)
│   │   ├── globals.css               # Global styles & CSS variables
│   │   ├── error.tsx                 # Error boundary
│   │   ├── not-found.tsx             # 404 page
│   │   ├── model-config/
│   │   │   └── page.tsx              # Model configuration page
│   │   ├── dashboard/
│   │   │   └── page.tsx              # Database dashboard
│   │   └── query-generator/
│   │       └── page.tsx              # Query generator interface
│   │
│   ├── components/                   # React components
│   │   ├── ui/                       # Reusable UI primitives
│   │   │   ├── badge.tsx             # Status badge component
│   │   │   ├── button.tsx            # Button with variants
│   │   │   ├── card.tsx              # Card container
│   │   │   ├── checkbox.tsx          # Accessible checkbox
│   │   │   ├── input.tsx             # Styled text input
│   │   │   ├── label.tsx             # Form label
│   │   │   └── select.tsx            # Dropdown select
│   │   ├── database-connection-card.tsx   # Main connection form
│   │   ├── model-configuration-card.tsx   # Model configuration form
│   │   ├── database-dashboard.tsx         # Dashboard component
│   │   └── neo4j-graph-visualization.tsx  # Graph viz component
│   │
│   ├── contexts/                     # React contexts
│   │   ├── DatabaseConnectionContext.tsx  # Connection state
│   │   └── ModelConfigurationContext.tsx  # Model configuration state
│   │
│   ├── hooks/                        # Custom React hooks
│   │   ├── useDatabaseConnection.ts  # Connection logic
│   │   └── useNLP.ts                 # NLP integration
│   │
│   ├── lib/                          # Utility libraries
│   │   └── utils.ts                  # Helper functions (cn, etc.)
│   │
│   └── types/                        # TypeScript definitions
│       └── index.ts                  # Shared type definitions
│
├── public/                           # Static assets
│   ├── favicon.ico
│   └── images/
│
├── .env.example                      # Environment template (committed)
├── .env.local                        # Local environment (gitignored)
├── .eslintrc.json                    # ESLint configuration
├── .prettierrc                       # Prettier configuration
├── jest.config.js                    # Jest testing config
├── jest.setup.js                     # Jest setup file
├── next.config.js                    # Next.js configuration
├── package.json                      # Dependencies & scripts
├── postcss.config.js                 # PostCSS configuration
├── tailwind.config.js                # Tailwind CSS configuration
├── tsconfig.json                     # TypeScript configuration
└── README.md                         # This file
```

### **Component Architecture**

```
DatabaseConnectionCard (Smart Component)
│
├── Form State Management (React Hook Form)
├── Validation (Zod Schema)
├── API Integration (fetch/axios)
│
├── UI Components (Dumb Components)
│   ├── Input (type="text", "password", etc.)
│   ├── Select (database type dropdown)
│   ├── Button (submit, cancel variants)
│   ├── Checkbox (SSL, remember credentials)
│   └── Label (accessible form labels)
│
└── Feedback Components
    ├── Loading Spinner
    ├── Success Message
    └── Error Alert
```

### **Design Patterns Used**

1. **Compound Components**: UI components with flexible composition
2. **Custom Hooks**: Reusable stateful logic extraction
3. **Context + Hooks**: Global state without prop drilling
4. **Render Props**: Flexible component composition
5. **Error Boundaries**: Graceful error handling
6. **Suspense**: Async component loading

---

## 🎨 **Design System**

### **Glass Morphism**

Modern, premium aesthetic with depth and transparency.

```css
.glass-card {
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: 0 8px 32px 0 rgba(31, 38, 135, 0.37);
}
```

**Features:**
- Backdrop blur effects (10px-20px)
- Semi-transparent backgrounds (opacity 0.1-0.3)
- Subtle border highlights
- Layered depth with box shadows
- Responsive across all devices

### **Animation System**

Smooth, performant animations with CSS and Framer Motion.

| Animation | Duration | Easing | Use Case |
|-----------|----------|--------|----------|
| **Fade In** | 0.3s | ease-in-out | Component entrance |
| **Fade Out** | 0.2s | ease-out | Component exit |
| **Float** | 3s (infinite) | ease-in-out | Background elements |
| **Hover Scale** | 0.2s | ease-out | Interactive elements |
| **Slide In** | 0.4s | cubic-bezier | Modals, drawers |
| **Spinner** | 0.8s (infinite) | linear | Loading states |

**Performance Considerations:**
- GPU-accelerated (transform, opacity)
- `will-change` for predictable animations
- `prefers-reduced-motion` support
- No layout shift (transform only)

### **Color Palette**

```javascript
// tailwind.config.js
colors: {
  primary: {
    50: '#f0f9ff',
    500: '#3b82f6',  // Main blue
    900: '#1e3a8a'
  },
  accent: {
    purple: '#8b5cf6',
    pink: '#ec4899'
  },
  status: {
    success: '#10b981',
    error: '#ef4444',
    warning: '#f59e0b',
    info: '#3b82f6'
  }
}
```

**Gradients:**
```css
.gradient-primary {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}
.gradient-accent {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}
```

### **Typography**

| Element | Font | Size | Weight | Line Height |
|---------|------|------|--------|-------------|
| H1 | Geist Sans | 3rem (48px) | 700 | 1.2 |
| H2 | Geist Sans | 2.25rem (36px) | 600 | 1.3 |
| H3 | Geist Sans | 1.875rem (30px) | 600 | 1.4 |
| Body | Geist Sans | 1rem (16px) | 400 | 1.6 |
| Small | Geist Sans | 0.875rem (14px) | 400 | 1.5 |
| Code | Geist Mono | 0.875rem (14px) | 400 | 1.5 |

### **Spacing System**

Tailwind's 8px-based spacing scale:
- **xs**: 0.5rem (8px)
- **sm**: 0.75rem (12px)
- **md**: 1rem (16px)
- **lg**: 1.5rem (24px)
- **xl**: 2rem (32px)
- **2xl**: 3rem (48px)

---

## 🚀 **Development Scripts**

| Command | Description | When to Use |
|---------|-------------|-------------|
| `npm run dev` | Start dev server (port 3000) | Local development |
| `npm run dev -- -p 3001` | Start on custom port | Port conflict |
| `npm run dev -- --turbo` | Dev with Turbopack (experimental) | Faster builds |
| `npm run build` | Create production build | Before deployment |
| `npm start` | Run production build | Test production locally |
| `npm run lint` | Run ESLint | Check code quality |
| `npm run lint:fix` | Auto-fix lint errors | Fix formatting issues |
| `npm run type-check` | Run TypeScript check | Verify types |
| `npm run format` | Format with Prettier | Code formatting |
| `npm run format:check` | Check formatting | CI/CD pipeline |
| `npm run test` | Run Jest tests | Unit testing |
| `npm run test:watch` | Watch mode testing | TDD workflow |
| `npm run test:coverage` | Coverage report | Check test coverage |
| `npm run analyze` | Bundle size analysis | Optimize bundles |
| `npm run clean` | Remove build artifacts | Fresh start |
| `npm run precommit` | Lint, type-check, and test | Before committing changes |

### **Pre-commit Hook (Recommended)**

```bash
# Install husky
npm install --save-dev husky lint-staged

# Add to package.json
{
  "lint-staged": {
    "*.{js,jsx,ts,tsx}": ["eslint --fix", "prettier --write"],
    "*.{css,scss}": ["prettier --write"]
  }
}
```

---

## 📱 **Responsive Design**

### **Breakpoints**

| Device | Min Width | Max Width | Layout |
|--------|-----------|-----------|--------|
| **Mobile** | 0 | 767px | Single column, stacked |
| **Tablet** | 768px | 1023px | 2-column grid, condensed |
| **Desktop** | 1024px | 1439px | Full layout, side-by-side |
| **Large Desktop** | 1440px | ∞ | Wide layout, more whitespace |

### **Mobile-First Approach**

```jsx
// Base styles (mobile)
<div className="p-4 text-sm">

// Tablet (md:)
<div className="p-4 md:p-6 text-sm md:text-base">

// Desktop (lg:)
<div className="p-4 md:p-6 lg:p-8 text-sm md:text-base lg:text-lg">
```

### **Touch Targets**

All interactive elements meet accessibility guidelines:
- **Minimum size**: 44×44px (Apple) / 48×48px (Android)
- **Spacing**: 8px minimum between targets
- **Hover states**: Disabled on touch devices

---

## 🔒 **Security Best Practices**

### **Input Sanitization**
```typescript
// XSS prevention with DOMPurify
import DOMPurify from 'isomorphic-dompurify';

const sanitizedHTML = DOMPurify.sanitize(userInput);
```

### **Environment Variables**
- ✅ Never commit `.env.local`
- ✅ Use `NEXT_PUBLIC_` prefix for client-side vars
- ✅ Keep API keys server-side only
- ✅ Rotate secrets regularly

### **Content Security Policy**
```javascript
// next.config.js
const securityHeaders = [
  {
    key: 'X-Frame-Options',
    value: 'SAMEORIGIN'
  },
  {
    key: 'X-Content-Type-Options',
    value: 'nosniff'
  },
  {
    key: 'X-XSS-Protection',
    value: '1; mode=block'
  }
];
```

---

## 🧪 **Testing Strategy**

### **Unit Tests** (Jest + React Testing Library)
```bash
# Run unit tests
npm run test

# Watch mode
npm run test:watch

# Coverage report
npm run test:coverage
```

### **Component Testing**
```typescript
import { render, screen, fireEvent } from '@testing-library/react';
import { Button } from '@/components/ui/button';

test('button renders and handles click', () => {
  const handleClick = jest.fn();
  render(<Button onClick={handleClick}>Click me</Button>);
  
  const button = screen.getByRole('button', { name: /click me/i });
  fireEvent.click(button);
  
  expect(handleClick).toHaveBeenCalledTimes(1);
});
```

### **Accessibility Testing**
```typescript
import { axe, toHaveNoViolations } from 'jest-axe';
expect.extend(toHaveNoViolations);

test('component has no accessibility violations', async () => {
  const { container } = render(<MyComponent />);
  const results = await axe(container);
  expect(results).toHaveNoViolations();
});
```

---

## 📊 **Performance Optimization**

### **Bundle Size Analysis**
```bash
npm run analyze

# Opens bundle analyzer in browser
# Shows chunk sizes and dependencies
```

### **Image Optimization**
```tsx
import Image from 'next/image';

<Image
  src="/logo.png"
  alt="Logo"
  width={200}
  height={50}
  priority  // LCP image
  placeholder="blur"
  blurDataURL="data:image/..."
/>
```

### **Code Splitting**
```tsx
// Dynamic imports for heavy components
const HeavyChart = dynamic(() => import('@/components/HeavyChart'), {
  loading: () => <Skeleton />,
  ssr: false  // Client-side only
});
```

### **Performance Metrics**

Target metrics (Lighthouse):
- **Performance**: 95+
- **Accessibility**: 100
- **Best Practices**: 95+
- **SEO**: 100

---

## 🚀 **Production Deployment**

### **Vercel (Recommended)**

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/yourusername/connect_database)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy to production
vercel --prod
```

**Environment Variables:**
- Configure in Vercel dashboard → Settings → Environment Variables
- Separate variables for Preview / Production

### **Docker**

```dockerfile
FROM node:18-alpine AS base

# Install dependencies only when needed
FROM base AS deps
RUN apk add --no-cache libc6-compat
WORKDIR /app
COPY package*.json ./
RUN npm ci

# Rebuild source code only when needed
FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# Production image
FROM base AS runner
WORKDIR /app

ENV NODE_ENV production

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs

EXPOSE 3000

ENV PORT 3000

CMD ["node", "server.js"]
```

```bash
# Build and run
docker build -t database-validator-frontend .
docker run -p 3000:3000 -e NEXT_PUBLIC_API_URL=https://api.domain.com database-validator-frontend
```

### **Production Checklist**

- [ ] Set `NEXT_PUBLIC_ENVIRONMENT=production`
- [ ] Configure proper `NEXT_PUBLIC_API_URL`
- [ ] Enable analytics (optional)
- [ ] Set up error tracking (Sentry)
- [ ] Configure CDN for static assets
- [ ] Enable gzip/brotli compression
- [ ] Set up SSL/TLS certificates
- [ ] Configure security headers
- [ ] Test all pages in production mode
- [ ] Run Lighthouse audit (95+ score)

---

## 🤝 **Contributing**

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'feat: add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open Pull Request

### **Code Standards**

- ✅ TypeScript strict mode
- ✅ ESLint + Prettier
- ✅ Component tests for new features
- ✅ Accessibility compliance (WCAG 2.1 AA)
- ✅ Responsive design (mobile-first)

---

## 📝 **License**

This project is licensed under the **MIT License** - see the [LICENSE](../LICENSE) file for details.

---

## 📞 **Support**

- 📖 **Documentation**: Check README files
- 🐛 **Bug Reports**: [Open an issue](https://github.com/yourusername/connect_database/issues)
- 💡 **Feature Requests**: [Open an issue](https://github.com/yourusername/connect_database/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/connect_database/discussions)

---

**Built with 💙 by designers & engineers**

*Modern, accessible, and production-ready database interface.*
