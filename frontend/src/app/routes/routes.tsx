import LandingPage from "../../features/landing/pages/LandingPage";
import LoginPages from "../../features/auth/pages/LoginPages";
import RegisterPages from "../../features/auth/pages/RegisterPages";
import AboutPage from "../../features/about/pages/AboutPage";
import NotFoundPage from "../../pages/NotFoundPage";
import PublicLayout from "../../components/layout/PulicLayout/PublicLayout";
import PrivateLayout from "../../components/layout/PrivateLayout/PrivateLayout";
import Homepage from "../../features/home/pages/Homepage";


export const appRoutes = [
    {
        path: "/",
        element: <PublicLayout />,
        children: [
        { index: true, element: <LandingPage /> },
        { path: "login", element: <LoginPages /> },
        { path: "register", element: <RegisterPages /> },
        { path: "about", element: <AboutPage /> },
        ],
    },
    {
        path: "/home",
        element: <PrivateLayout />,
        children: [
        { index: true, element: <Homepage /> },
        ],
    },
    {
        path: "*",
        element: <NotFoundPage />,
    },
]