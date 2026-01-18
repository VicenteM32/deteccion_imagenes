import { initializeApp } from "firebase/app";
import {
  getAuth,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signInWithRedirect,
  getRedirectResult,
  GoogleAuthProvider,
  signOut,
  onAuthStateChanged,
  browserLocalPersistence,
  connectAuthEmulator
  // **No importes "type User" aquí**
} from "firebase/auth";
import { getStorage, connectStorageEmulator } from "firebase/storage";

// Tu configuración, idealmente en .env:
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: "digitala-spa.firebaseapp.com",
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: "digitala-spa.appspot.com",
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
  measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const storage = getStorage(app);
const googleProvider = new GoogleAuthProvider();

auth.setPersistence(browserLocalPersistence);

// SOLO SI usas emuladores locales de Firebase
if (import.meta.env.DEV && true) { // cambia a "true" si los necesitas
  console.log('🔧 Using Firebase Emulators');
  connectAuthEmulator(auth, "http://127.0.0.1:9099");
  connectStorageEmulator(storage, "127.0.0.1", 9199);
}

export { auth, storage, googleProvider };

// Authentication functions
export const loginWithEmailPassword = (email: string, password: string) =>
  signInWithEmailAndPassword(auth, email, password);

export const registerWithEmailPassword = (email: string, password: string) =>
  createUserWithEmailAndPassword(auth, email, password);

export const loginWithGoogle = () =>
  signInWithRedirect(auth, googleProvider);

export const getGoogleRedirectResult = () =>
  getRedirectResult(auth);

export const logoutUser = () =>
  signOut(auth);

// El tipo "User" importalo así en tus archivos TSX: import type { User } from "firebase/auth"
export const onAuthChange = (callback: (user: any) => void) =>
  onAuthStateChanged(auth, callback);
