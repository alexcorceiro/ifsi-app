import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { loginUser } from "../api/auth.api";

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

  const email = formData.email.trim();
  const password = formData.password.trim();

  if (!email || !password) {
    toast.error("Veuillez remplir tous les champs.");
    return;
  }

  try {
    setIsSubmitting(true);

    const data = await loginUser({
      email,
      password,
    });

    if (data?.tokens?.access_token) {
      localStorage.setItem("access_token", data.tokens.access_token);
    }

    if (data?.tokens?.refresh_token) {
      localStorage.setItem("refresh_token", data.tokens.refresh_token);
    }

    if (data?.user) {
      localStorage.setItem("user", JSON.stringify(data.user));
    }

    if (formData.remember_device) {
      localStorage.setItem("remember_device", "true");
    } else {
      localStorage.removeItem("remember_device");
    }

    toast.success("Connexion réussie.");
    navigate("/home");
  } catch (error: unknown) {
    let message = "Échec de la connexion. Vérifiez vos identifiants.";

    if (typeof error === "object" && error !== null && "response" in error) {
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