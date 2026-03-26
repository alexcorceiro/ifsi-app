import type { ReactNode } from "react";
import Header from "../HeaderBar/Header";
import Footer from "../FooterBar/Footer";
import "./app-layout.css"

type AppLayoutProps = {
  children: ReactNode;
};

export default function AppLayout({ children }: AppLayoutProps) {
  return (
    <div className="app-layout">
      <Header/>
      <main className="app-main">{children}</main>
      <Footer/>
    </div>
  )
}
