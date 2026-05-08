import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import { registerUser } from "../api/auth.api";

export default function RegisterForm() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    confirm_password: "",
  });

  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const { name, value } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleSubmit: React.FormEventHandler<HTMLFormElement> = async (
    event
  ) => {
    event.preventDefault();

    const firstName = formData.first_name.trim();
    const lastName = formData.last_name.trim();
    const email = formData.email.trim();
    const password = formData.password.trim();
    const confirmPassword = formData.confirm_password.trim();

    if (!firstName || !lastName || !email || !password || !confirmPassword) {
      toast.error("Veuillez remplir tous les champs.");
      return;
    }

    if (password.length < 12) {
      toast.error("Le mot de passe doit contenir au moins 12 caractères.");
      return;
    }

    if (password !== confirmPassword) {
      toast.error("Les mots de passe ne correspondent pas.");
      return;
    }

    try {
      setIsSubmitting(true);

      const payload = {
        first_name: firstName,
        last_name: lastName,
        email,
        password,
      };

      await registerUser(payload);

      toast.success("Compte créé avec succès.");
      navigate("/login");
    } catch (error: unknown) {
      let message = "Échec de l’inscription. Vérifiez les informations.";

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
      }

      toast.error(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <form className="auth-form" onSubmit={handleSubmit}>
      <div className="auth-field">
        <label htmlFor="first_name">Prénom</label>
        <input
          id="first_name"
          name="first_name"
          type="text"
          placeholder="Jean"
          value={formData.first_name}
          onChange={handleChange}
          autoComplete="given-name"
        />
      </div>

      <div className="auth-field">
        <label htmlFor="last_name">Nom</label>
        <input
          id="last_name"
          name="last_name"
          type="text"
          placeholder="Dupont"
          value={formData.last_name}
          onChange={handleChange}
          autoComplete="family-name"
        />
      </div>

      <div className="auth-field">
        <label htmlFor="register-email">Adresse email</label>
        <input
          id="register-email"
          name="email"
          type="email"
          placeholder="nom@etudiant-ifsi.fr"
          value={formData.email}
          onChange={handleChange}
          autoComplete="email"
        />
      </div>

      <div className="auth-field">
        <label htmlFor="register-password">Mot de passe</label>
        <input
          id="register-password"
          name="password"
          type="password"
          placeholder="Minimum 12 caractères"
          value={formData.password}
          onChange={handleChange}
          autoComplete="new-password"
        />
        <small>Doit contenir au moins 12 caractères</small>
      </div>

      <div className="auth-field">
        <label htmlFor="confirm-password">Confirmer le mot de passe</label>
        <input
          id="confirm-password"
          name="confirm_password"
          type="password"
          placeholder="Confirmez votre mot de passe"
          value={formData.confirm_password}
          onChange={handleChange}
          autoComplete="new-password"
        />
      </div>

      <button type="submit" className="auth-button" disabled={isSubmitting}>
        {isSubmitting ? "Inscription..." : "S’inscrire"}
      </button>

      <p className="auth-switch">
        Vous avez déjà un compte ? <Link to="/login">Se connecter</Link>
      </p>
    </form>
  );
}