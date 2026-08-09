import { NextResponse, type NextRequest } from "next/server";

const REFRESH_COOKIE = "cg_refresh";

const protectedPrefixes = [
  "/dashboard",
  "/projects",
  "/reviews",
  "/reports",
  "/ai-chat",
  "/analytics",
  "/settings",
  "/profile",
  "/integrations",
  "/organization",
  "/invitations",
];

const authRoutes = ["/login", "/register", "/forgot-password"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const hasSession = Boolean(request.cookies.get(REFRESH_COOKIE)?.value);

  const isProtected = protectedPrefixes.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`),
  );
  const isAuthRoute = authRoutes.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`),
  );

  if (isProtected && !hasSession) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", pathname);
    return NextResponse.redirect(loginUrl);
  }

  if (isAuthRoute && hasSession) {
    return NextResponse.redirect(new URL("/dashboard", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/projects/:path*",
    "/reviews/:path*",
    "/reports/:path*",
    "/ai-chat/:path*",
    "/analytics/:path*",
    "/settings/:path*",
    "/profile",
    "/profile/:path*",
    "/integrations/:path*",
    "/organization/:path*",
    "/invitations/:path*",
    "/login",
    "/register",
    "/forgot-password",
  ],
};
