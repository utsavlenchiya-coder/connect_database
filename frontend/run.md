# How to Run DataConnect Frontend

This guide will help you set up and run the DataConnect frontend application.

## Prerequisites

Before running the application, make sure you have the following installed:

- **Node.js** (version 18.0.0 or higher)
- **npm** (version 8.0.0 or higher)
- **Git** (for version control)

### Check Your Installation

```bash
# Check Node.js version
node --version

# Check npm version
npm --version

# Check Git version
git --version
```

## Quick Start

### 1. Navigate to Frontend Directory

```bash
cd /home/root493/Desktop/inexture/d/connect_database/frontend
```

### 2. Install Dependencies

```bash
npm install
```

This will install all the required packages listed in `package.json`.

### 3. Set Up Environment Variables

```bash
# Copy the example environment file
cp env.example .env.local

# Edit the environment file (optional for basic setup)
nano .env.local
```

### 4. Start Development Server

```bash
npm run dev
```

The application will start on `http://localhost:3000`

## Available Scripts

### Development

```bash
# Start development server with hot reload
npm run dev

# Start development server on specific port
npm run dev -- -p 3001
```

### Production

```bash
# Build for production
npm run build

# Start production server
npm run start

# Build and start in one command
npm run build && npm run start
```

### Code Quality

```bash
# Run ESLint to check code quality
npm run lint

# Fix ESLint errors automatically
npm run lint:fix

# Check TypeScript types
npm run type-check

# Format code with Prettier
npm run format

# Check code formatting
npm run format:check
```

### Testing

```bash
# Run all tests
npm run test

# Run tests in watch mode
npm run test:watch

# Run tests with coverage report
npm run test:coverage
```

### Analysis

```bash
# Analyze bundle size
npm run analyze

# Clean build artifacts
npm run clean
```

## Environment Configuration

### Environment Variables

Create a `.env.local` file in the frontend directory:

```bash
# Application
NEXT_PUBLIC_APP_NAME="DataConnect"
NEXT_PUBLIC_APP_VERSION="1.0.0"

# API Configuration
NEXT_PUBLIC_API_URL="http://localhost:3001/api"

# Feature Flags
NEXT_PUBLIC_ENABLE_ANALYTICS="false"
NEXT_PUBLIC_ENABLE_DEBUG="false"
```

### Development vs Production

- **Development**: Uses `.env.local` for local development
- **Production**: Uses environment variables set by your hosting platform

## Troubleshooting

### Common Issues

#### 1. Port Already in Use

```bash
# Error: Port 3000 is already in use
# Solution: Use a different port
npm run dev -- -p 3001
```

#### 2. Node Modules Issues

```bash
# Clear npm cache and reinstall
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

#### 3. TypeScript Errors

```bash
# Check TypeScript configuration
npm run type-check

# Restart TypeScript server in your IDE
# VS Code: Ctrl+Shift+P -> "TypeScript: Restart TS Server"
```

#### 4. Build Errors

```bash
# Clean and rebuild
npm run clean
npm run build
```

### Performance Issues

#### 1. Slow Development Server

```bash
# Increase Node.js memory limit
NODE_OPTIONS="--max-old-space-size=4096" npm run dev
```

#### 2. Large Bundle Size

```bash
# Analyze bundle size
npm run analyze
```

## Deployment

### Vercel (Recommended)

1. **Install Vercel CLI**
   ```bash
   npm i -g vercel
   ```

2. **Deploy**
   ```bash
   vercel
   ```

3. **Set Environment Variables**
   - Go to Vercel Dashboard
   - Project Settings → Environment Variables
   - Add your environment variables

### Docker

1. **Create Dockerfile**
   ```dockerfile
   FROM node:18-alpine
   WORKDIR /app
   COPY package*.json ./
   RUN npm ci --only=production
   COPY . .
   RUN npm run build
   EXPOSE 3000
   CMD ["npm", "start"]
   ```

2. **Build and Run**
   ```bash
   docker build -t dataconnect-frontend .
   docker run -p 3000:3000 dataconnect-frontend
   ```

### Manual Deployment

1. **Build the Application**
   ```bash
   npm run build
   ```

2. **Start Production Server**
   ```bash
   npm run start
   ```

## Development Workflow

### 1. Daily Development

```bash
# Start your day
cd frontend
npm run dev

# Make changes to your code
# The browser will automatically reload

# Before committing
npm run lint:fix
npm run format
npm run type-check
npm run test
```

### 2. Feature Development

```bash
# Create a new branch
git checkout -b feature/new-feature

# Develop your feature
npm run dev

# Test your changes
npm run test

# Commit your changes
git add .
git commit -m "feat: add new feature"

# Push to remote
git push origin feature/new-feature
```

### 3. Code Review

```bash
# Check code quality
npm run lint
npm run type-check
npm run test:coverage

# Format code
npm run format
```

## Project Structure

```
frontend/
├── src/
│   ├── app/                    # Next.js App Router
│   ├── components/             # React components
│   ├── hooks/                  # Custom React hooks
│   ├── lib/                    # Utility functions
│   └── types/                  # TypeScript types
├── public/                     # Static assets
├── package.json                # Dependencies
├── next.config.js              # Next.js config
├── tailwind.config.js          # Tailwind config
├── tsconfig.json               # TypeScript config
└── README.md                   # Documentation
```

## Support

If you encounter any issues:

1. **Check the console** for error messages
2. **Review the logs** in your terminal
3. **Check the documentation** in README.md
4. **Search for similar issues** in the project repository
5. **Create an issue** if the problem persists

## Next Steps

After successfully running the application:

1. **Explore the UI** - Navigate through the database connection interface
2. **Test the features** - Try connecting to different database types
3. **Customize the design** - Modify colors, animations, and layout
4. **Add new features** - Extend the functionality as needed
5. **Deploy to production** - Use one of the deployment methods above

---

**Happy Coding! 🚀**
