'use client';

import { useMemo, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { adminApi } from '@/lib/api';

const schema = z.object({
    email: z
        .string()
        .email('Enter a valid email')
        .transform((v) => v.trim()),
    password: z.string().min(4, 'Password is required'),
});

type FormValues = z.infer<typeof schema>;

function getErrorMessage(error: unknown): string {
    if (typeof error === 'string') return error;
    if (error && typeof error === 'object') {
        const anyErr = error as any;
        const detail = anyErr?.response?.data?.detail;
        if (typeof detail === 'string') return detail;
        const msg = anyErr?.message;
        if (typeof msg === 'string') return msg;
    }
    return 'Login failed';
}

export default function AdminLoginClient() {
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
            email: 'admin@admin.com',
            password: 'admin1234',
        },
    });

    const onSubmit = async (values: FormValues) => {
        setSubmitError(null);
        try {
            const res = await adminApi.post<{ token: string }>('/admin/auth/login', values);
            localStorage.setItem('admin_token', res.data.token);
            window.dispatchEvent(new Event('admin_token_changed'));
            router.push(nextUrl);
        } catch (err) {
            setSubmitError(getErrorMessage(err));
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center px-4 py-12">
            <div className="card card-pad w-full max-w-md">
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Admin sign in</h1>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                    Sign in to manage pipelines, seeding, and moderation.
                </p>

                {submitError && <div className="error-box">{submitError}</div>}

                <form
                    onSubmit={handleSubmit(onSubmit)}
                    className="mt-6 space-y-4"
                >
                    <div>
                        <label className="label">Admin email</label>
                        <input
                            type="email"
                            autoComplete="email"
                            {...register('email')}
                            className="input"
                        />
                        {errors.email && <p className="error-text">{errors.email.message}</p>}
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
            </div>
        </div>
    );
}
