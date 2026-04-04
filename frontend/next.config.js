/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  images: {
    domains: [
      "static.zara.net",
      "static.nike.com",
      "image.hm.com",
      "assets.adidas.com",
      "images.asos-media.com",
    ],
    unoptimized: true,
  },
};

module.exports = nextConfig;
