import { type RouteConfig, index, route } from "@react-router/dev/routes";

export default [
  index("routes/home.tsx"),
  route("slots", "routes/slots.tsx"),
  route("roulette", "routes/roulette.tsx"),
  route("vip", "routes/vip.tsx"),
] satisfies RouteConfig;
