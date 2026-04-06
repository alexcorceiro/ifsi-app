import type { ReactNode } from "react";
import Navbar from "../Navbar/Navbar";
import Sidebar from "../Siderbar/Sidebar";
import "./Appshell.css"

type AppShellProps = {
  children: ReactNode;
};

export default function AppShell({ children }: AppShellProps) {
  return (
    <div className="app-shell">
      <aside className="app-shell__sidebar">
        <Sidebar />
      </aside>

      <div className="app-shell__main">
        <Navbar />
        <main className="app-shell__content">{children}</main>
      </div>
    </div>
  );
}