/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/supabase/:path*",
        destination: "https://sfikhpiqtfhgspzwbil.supabase.co/:path*",
      },
    ];
  },
};

export default nextConfig;
