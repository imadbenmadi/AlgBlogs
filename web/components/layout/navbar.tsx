"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Search, Bell, User } from "lucide-react";

export function Navbar() {
  return (
    <nav className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="container flex h-16 items-center justify-between">
        <div className="flex items-center gap-6">
          <Link href="/" className="flex items-center space-x-2">
            <span className="text-2xl font-bold text-primary">AlgBlogs</span>
          </Link>

          <div className="relative hidden md:block">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              type="search"
              placeholder="Search posts, topics..."
              className="w-80 pl-10"
            />
          </div>
        </div>

        <div className="flex items-center gap-4">
          <Link href="/trending">
            <Button variant="ghost">Trending</Button>
          </Link>
          <Link href="/explore">
            <Button variant="ghost">Explore</Button>
          </Link>
          
          <Button variant="ghost" size="icon">
            <Bell className="h-5 w-5" />
          </Button>

          <Link href="/login">
            <Button variant="default">Sign In</Button>
          </Link>
        </div>
      </div>
    </nav>
  );
}
