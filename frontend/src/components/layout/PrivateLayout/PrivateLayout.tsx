import { Outlet, Navigate , useLocation} from "react-router-dom"
import Sidebar from "../Siderbar/Sidebar"
import Navbar from "../Navbar/Navbar"
import "./private-layout.css"
import { getAccessToken } from "../../../features/auth/hooks/auth.storage"

export default function PrivateLayout() {
    const location = useLocation();
  const token = getAccessToken();

  if (!token) {
    return <Navigate to="/login" replace state={{ from: location }} />;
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
