/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/v1/solpulse/:path*",
        destination: "http://127.0.0.1:18095/api/v1/solpulse/:path*",
      },
    ];
  },
};

export default nextConfig;
