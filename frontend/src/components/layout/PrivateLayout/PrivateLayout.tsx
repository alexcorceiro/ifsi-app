import { Outlet, Navigate } from "react-router-dom"
import Sidebar from "../Siderbar/Sidebar"
import Navbar from "../Navbar/Navbar"
import "./private-layout.css"

export default function PrivateLayout() {
  const token = localStorage.getItem("access_token")

  if(!token){
    return <Navigate to="/login" replace />;
  }
  return (
      <div className="private-layout">
      <aside className="private-layout__sidebar">
        <Sidebar />
      </aside>

      <div className="private-layout__main">
        <Navbar />
        <main className="private-layout__content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
