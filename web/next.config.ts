import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Allow images from any domain (article thumbnails)
  images: { unoptimized: true },
  // Expose only safe env vars to the browser
  env: {
    NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL ?? "",
  },
};

export default nextConfig;
