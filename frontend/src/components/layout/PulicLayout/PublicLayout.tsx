import { Outlet } from "react-router-dom"
import Header from "../HeaderBar/Header"
import Footer from "../FooterBar/Footer"
import "./public-layout.css"

export default function PublicLayout() {
  return (
    <div className="public-layout">
      <Header/>
      <main className="public-layout__main">
        <Outlet/>
      </main>
      <Footer/>
    </div>
  )
}
