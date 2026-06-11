import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { AnalysisResult } from "./types";

interface AppState {
  recent: AnalysisResult[];
  current: AnalysisResult | null;
  status: "idle" | "loading" | "success" | "error";
  error: string | null;
  mockMode: boolean;
  darkMode: boolean;
  setStatus: (s: AppState["status"]) => void;
  setError: (e: string | null) => void;
  setCurrent: (r: AnalysisResult | null) => void;
  pushRecent: (r: AnalysisResult) => void;
  clearRecent: () => void;
  toggleMock: () => void;
  toggleDark: () => void;
}

export const useApp = create<AppState>()(
  persist(
    (set) => ({
      recent: [],
      current: null,
      status: "idle",
      error: null,
      mockMode: false,
      darkMode: false,
      setStatus: (status) => set({ status }),
      setError: (error) => set({ error }),
      setCurrent: (current) => set({ current }),
      pushRecent: (r) =>
        set((s) => ({ recent: [r, ...s.recent].slice(0, 10) })),
      clearRecent: () => set({ recent: [] }),
      toggleMock: () => set((s) => ({ mockMode: !s.mockMode })),
      toggleDark: () => {
        set((s) => {
          const next = !s.darkMode;
          if (typeof document !== "undefined") {
            document.documentElement.classList.toggle("dark", next);
          }
          return { darkMode: next };
        });
      },
    }),
    {
      name: "fni-store",
      partialize: (s) => ({
        recent: s.recent,
        mockMode: s.mockMode,
        darkMode: s.darkMode,
      }),
    }
  )
);
