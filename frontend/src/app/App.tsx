import AppRouter from "./routes/AppRouter";
import { ToastContainer } from "react-toastify";

export default function App() {
  return (
    <>
    <AppRouter/>
    <ToastContainer position="top-right" autoClose={3000} />
    </>
    
  );
}