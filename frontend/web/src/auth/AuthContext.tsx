import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useDispatch } from "react-redux";
import {
  api,
  SESSION_EXPIRED_EVENT,
  useLoginMutation,
  useLogoutMutation,
  useMeQuery,
  useRegisterMutation,
} from "../api/api";
import type { AppUser } from "../api/types";

interface AuthContextValue {
  user: AppUser | null;
  ready: boolean;
  signIn(email: string, password: string): Promise<void>;
  signUp(name: string, email: string, password: string): Promise<void>;
  signOut(): Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AppUser | null>(null);
  const dispatch = useDispatch();
  const session = useMeQuery();
  const [loginRequest] = useLoginMutation();
  const [registerRequest] = useRegisterMutation();
  const [logoutRequest] = useLogoutMutation();
  const sessionUser = session.data?.user;

  useEffect(() => {
    if (sessionUser) setUser(sessionUser);
  }, [sessionUser]);

  // A data request returned 401: drop cached data and route back to /login.
  useEffect(() => {
    const expire = () => {
      dispatch(api.util.resetApiState());
      setUser(null);
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, expire);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, expire);
  }, [dispatch]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      ready:
        !session.isLoading &&
        (!sessionUser || user?.id === sessionUser.id),
      async signIn(email, password) {
        const response = await loginRequest({ email, password }).unwrap();
        setUser(response.user);
      },
      async signUp(name, email, password) {
        const response = await registerRequest({ name, email, password }).unwrap();
        setUser(response.user);
      },
      async signOut() {
        await logoutRequest().unwrap();
        setUser(null);
      },
    }),
    [
      user,
      session.isLoading,
      sessionUser?.id,
      loginRequest,
      registerRequest,
      logoutRequest,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider.");
  return context;
}
