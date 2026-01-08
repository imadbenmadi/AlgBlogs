export interface User {
  id: string;
  email: string;
  username: string;
  displayName?: string | null;
  avatarUrl?: string | null;
  bio?: string | null;
  wilayaId?: number | null;
  interests: string[];
  role: 'USER' | 'MODERATOR' | 'ADMIN';
  isVerified: boolean;
  createdAt: Date;
  updatedAt: Date;
}

export interface UserProfile extends User {
  _count?: {
    posts: number;
    comments: number;
  };
}

export interface CreateUserInput {
  email: string;
  username: string;
  password: string;
  displayName?: string;
}

export interface UpdateUserInput {
  displayName?: string;
  bio?: string;
  avatarUrl?: string;
  wilayaId?: number;
  interests?: string[];
}
