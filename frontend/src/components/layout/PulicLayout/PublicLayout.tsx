import { Outlet , Navigate, useLocation} from "react-router-dom"
import Header from "../HeaderBar/Header"
import Footer from "../FooterBar/Footer"
import "./public-layout.css"
import { getAccessToken } from "../../../features/auth/hooks/auth.storage"

export default function PublicLayout() {
   const location = useLocation();
  const token = getAccessToken();

  const isAuthPage =
    location.pathname === "/login" || location.pathname === "/register";

  if (token && isAuthPage) {
    return <Navigate to="/home" replace />;
  }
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
