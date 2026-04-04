import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { loginUser, fetchMe } from "../api/auth.api";
import {
  saveAuthSession,
  clearAuthSession,
  getAccessToken,
} from "../hooks/auth.storage";

export default function LoginForm() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    email: "",
    password: "",
    remember_device: false,
  });

  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value, type, checked } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleSubmit: React.FormEventHandler<HTMLFormElement> = async (event) => {
    event.preventDefault();

    if (isSubmitting) return;

    const email = formData.email.trim();
    const password = formData.password.trim();

    if (!email || !password) {
      toast.error("Veuillez remplir tous les champs.");
      return;
    }

    setIsSubmitting(true);

    try {
      const data = await loginUser({
        email,
        password,
      });

      console.log("[LOGIN] response =", data);

      if (!data?.tokens?.access_token) {
        throw new Error("Le serveur n'a pas retourné d'access token.");
      }

      saveAuthSession(data, formData.remember_device);

      const storedAccessToken = getAccessToken();

      console.log("[LOGIN] stored access token =", storedAccessToken);
      console.log(
        "[LOGIN] session access token =",
        sessionStorage.getItem("access_token")
      );
      console.log(
        "[LOGIN] local access token =",
        localStorage.getItem("access_token")
      );

      if (!storedAccessToken) {
        throw new Error("Le token n'a pas pu être stocké correctement.");
      }

      try {
        const me = await fetchMe();
        console.log("[LOGIN] /auth/me =", me);
      } catch (meError) {
        console.error(
          "Erreur lors du chargement de /auth/me après login :",
          meError
        );
        throw new Error(
          "Connexion reçue, mais le profil utilisateur n'a pas pu être validé."
        );
      }

      toast.success("Connexion réussie.");
      navigate("/home", { replace: true });
    } catch (error: unknown) {
      console.error("[LOGIN] error =", error);

      clearAuthSession();

      let message = "Échec de la connexion. Vérifiez vos identifiants.";

      if (
        typeof error === "object" &&
        error !== null &&
        "response" in error
      ) {
        const err = error as {
          response?: {
            data?: {
              detail?: string;
              message?: string;
            };
          };
        };

        message =
          err.response?.data?.detail ||
          err.response?.data?.message ||
          message;
      } else if (error instanceof Error && error.message) {
        message = error.message;
      }

      toast.error(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form className="auth-form" onSubmit={handleSubmit}>
      <div className="auth-field">
        <label htmlFor="email">Identifiant</label>
        <input
          id="email"
          name="email"
          type="email"
          placeholder="Entrez votre identifiant"
          value={formData.email}
          onChange={handleChange}
          autoComplete="email"
        />
      </div>

      <div className="auth-field">
        <div className="auth-field__row">
          <label htmlFor="password">Mot de passe</label>
          <Link to="/forgot-password">Mot de passe oublié ?</Link>
        </div>

        <input
          id="password"
          name="password"
          type="password"
          placeholder="Entrez votre mot de passe"
          value={formData.password}
          onChange={handleChange}
          autoComplete="current-password"
        />
      </div>

      <label className="auth-checkbox">
        <input
          name="remember_device"
          type="checkbox"
          checked={formData.remember_device}
          onChange={handleChange}
        />
        <span>Se souvenir de cet appareil</span>
      </label>

      <button type="submit" className="auth-button" disabled={isSubmitting}>
        {isSubmitting ? "Connexion..." : "Se connecter"}
      </button>

      <p className="auth-switch">
        Pas encore de compte ? <Link to="/register">S'inscrire</Link>
      </p>
    </form>
  );
}