'use client';

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { authApi } from '@/lib/api';

const schema = z.object({
    identifier: z
        .string()
        .min(3, 'Enter your email or phone')
        .transform((v) => v.trim())
        .refine(
            (v) => {
                if (v.includes('@')) {
                    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
                }
                return /^\+?[0-9]{8,15}$/.test(v);
            },
            { message: 'Enter a valid email or phone' },
        ),
    password: z.string().min(6, 'Password must be at least 6 characters'),
});

type FormValues = z.infer<typeof schema>;

function getErrorMessage(error: unknown): string {
    if (typeof error === 'string') return error;
    if (error && typeof error === 'object') {
        const anyErr = error as any;
        const detail = anyErr?.response?.data?.detail;
        if (typeof detail === 'string') return detail;
        if (Array.isArray(detail) && detail.length > 0) {
            const msg = detail[0]?.msg;
            if (typeof msg === 'string') return msg;
        }
        const msg = anyErr?.message;
        if (typeof msg === 'string') return msg;
    }
    return 'Login failed. Please try again.';
}

export default function LoginClient() {
    const router = useRouter();
    const searchParams = useSearchParams();
    const nextUrl = useMemo(() => searchParams.get('next') || '/', [searchParams]);
    const [submitError, setSubmitError] = useState<string | null>(null);

    const {
        register,
        handleSubmit,
        formState: { errors, isSubmitting },
    } = useForm<FormValues>({
        resolver: zodResolver(schema),
        defaultValues: {
            identifier: '',
            password: '',
        },
    });

    const onSubmit = async (values: FormValues) => {
        setSubmitError(null);
        try {
            const { token } = await authApi.login(values);
            localStorage.setItem('auth_token', token);
            window.dispatchEvent(new Event('auth_token_changed'));
            router.push(nextUrl);
        } catch (err) {
            setSubmitError(getErrorMessage(err));
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center px-4 py-12">
            <div className="card card-pad w-full max-w-md">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Sign in</h1>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                    Welcome back. Enter your credentials to continue.
                </p>

                {submitError && <div className="error-box">{submitError}</div>}

                <form
                    onSubmit={handleSubmit(onSubmit)}
                    className="mt-6 space-y-4"
                >
                    <div>
                        <label className="label">Email or phone</label>
                        <input
                            type="text"
                            autoComplete="username"
                            {...register('identifier')}
                            className="input"
                        />
                        {errors.identifier && (
                            <p className="error-text">{errors.identifier.message}</p>
                        )}
                    </div>

                    <div>
                        <label className="label">Password</label>
                        <input
                            type="password"
                            autoComplete="current-password"
                            {...register('password')}
                            className="input"
                        />
                        {errors.password && <p className="error-text">{errors.password.message}</p>}
                    </div>

                    <button
                        type="submit"
                        disabled={isSubmitting}
                        className="btn btn-primary w-full"
                    >
                        {isSubmitting ? 'Signing in...' : 'Sign in'}
                    </button>
                </form>

                <p className="mt-6 text-sm text-gray-600 dark:text-gray-400">
                    New here?{' '}
                    <Link
                        href="/register"
                        className="text-primary-500 hover:text-primary-600 font-medium"
                    >
                        Create an account
                    </Link>
                </p>
            </div>
        </div>
    );
}
