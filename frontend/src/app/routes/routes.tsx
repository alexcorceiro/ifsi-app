import LandingPage from "../../features/landing/pages/LandingPage";
import LoginPages from "../../features/auth/pages/LoginPages";
import RegisterPages from "../../features/auth/pages/RegisterPages";
import AboutPage from "../../features/about/pages/AboutPage";
import NotFoundPage from "../../pages/NotFoundPage";
import PublicLayout from "../../components/layout/PulicLayout/PublicLayout";
import PrivateLayout from "../../components/layout/PrivateLayout/PrivateLayout";
import Homepage from "../../features/home/pages/Homepage";
import CoursesManagementPage from "../../features/courses/CoursesManagementPage";
import CourseDetailsPage from "../../features/courses/CourseDetailsPage";
import CourseCreatePage from "../../features/courses/pages/CourseCreatePage";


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
        path: "/",
        element: <PrivateLayout />,
        children: [
        { path: "home", element: <Homepage /> },

        // Gestion des cours
        { path: "management/courses", element: <CoursesManagementPage /> },
        { path: "management/courses/:courseId", element: <CourseDetailsPage /> },
        { path: "management/courses/new", element: <CourseCreatePage /> },
        // { path: "management/courses/:id/edit", element: <CourseEditPage /> },
        ],
    },
    {
        path: "*",
        element: <NotFoundPage />,
    },
]