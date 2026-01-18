import React, { createContext, useContext, useEffect, useState, ReactNode } from "react";
import {
  onAuthChange,
  loginWithEmailPassword,
  loginWithGoogle,
  logoutUser,
} from "@/lib/firebase";
import type { User } from "firebase/auth";

interface AuthContextType {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  loginWithGoogle: () => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const unsubscribe = onAuthChange((firebaseUser) => {
      setUser(firebaseUser);
      setLoading(false);
    });
    return unsubscribe;
  }, []);

  const login = async (email: string, password: string) => {
    setLoading(true);
    await loginWithEmailPassword(email, password);
    setLoading(false);
  };

  const loginWithGoogleHandler = async () => {
    setLoading(true);
    await loginWithGoogle();
    setLoading(false);
  };

  const logout = async () => {
    setLoading(true);
    await logoutUser();
    setLoading(false);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        loginWithGoogle: loginWithGoogleHandler,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

// ESTE ES EL UNICO useAuth QUE DEBES USAR:
export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};
