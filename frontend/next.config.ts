import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Environment variables are configured via .env.local or Vercel dashboard:
  // - NEXT_PUBLIC_API_URL: Backend API base URL (e.g. https://admission-intelligence-api.onrender.com)
  //
  // For Vercel deployment, set NEXT_PUBLIC_API_URL in the Vercel project settings
  // under Settings > Environment Variables.

  // Output standalone build for optimized production deployment
  output: "standalone",
};

export default nextConfig;
