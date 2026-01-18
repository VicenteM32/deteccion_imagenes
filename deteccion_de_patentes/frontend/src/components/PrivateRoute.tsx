// src/components/PrivateRoute.tsx
import type { ReactNode } from 'react';
import { Route, useLocation } from 'wouter';
import { useAuth } from '../context/auth-context';
import { Loader2 } from 'lucide-react';

interface PrivateRouteProps {
  path: string;
  children: ReactNode;
}

export function PrivateRoute({ path, children }: PrivateRouteProps) {
  const { user, loading } = useAuth();
  const [, setLocation] = useLocation();

  if (loading) {
    return (
      <div className="flex justify-center items-center h-screen">
        <Loader2 className="h-12 w-12 animate-spin text-blue-600" />
      </div>
    );
  }

  if (!user) {
    setLocation('/login');
    return null;
  }

  return <Route path={path}>{children}</Route>;
}
