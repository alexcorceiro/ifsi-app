
import { useState } from "react";
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  MenuItem,
  Switch,
  FormControlLabel,
  Box,
  Typography,
  Divider,
  Alert,
  Paper,
} from "@mui/material";

import { createUE } from "../../api/ue.api";
import type { UEItemApi } from "../../api/ue.api";

interface CreateUEModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: (ue: UEItemApi) => void;
}

interface CreateUEForm {
  program_id: number;
  code: string;
  title: string;
  year_no: number;
  semester_no: number;
  ects: number;
  order_no: number;
  description: string;
  is_active: boolean;
}

const DEFAULT_FORM: CreateUEForm = {
  program_id: 1,
  code: "",
  title: "",
  year_no: 1,
  semester_no: 1,
  ects: 0,
  order_no: 0,
  description: "",
  is_active: true,
};

export default function CreateUEModal({
  open,
  onClose,
  onCreated,
}: CreateUEModalProps) {
  const [form, setForm] = useState<CreateUEForm>(DEFAULT_FORM);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function updateField<K extends keyof CreateUEForm>(
    field: K,
    value: CreateUEForm[K]
  ) {
    setForm((prev) => ({
      ...prev,
      [field]: value,
    }));

    if (error) setError("");
  }

  function resetAndClose() {
    setForm(DEFAULT_FORM);
    setError("");
    onClose();
  }

  async function handleSubmit() {
  if (!form.code.trim()) {
    setError("Le code UE est obligatoire.");
    return;
  }

  if (!form.title.trim()) {
    setError("Le titre est obligatoire.");
    return;
  }

  try {
    setLoading(true);

    const payload = {
      program_id: form.program_id ?? 1, // IMPORTANT
      code: form.code.trim(),
      title: form.title.trim(),
      description: form.description || null,
      year_no: form.year_no ?? 1,
      semester_no: form.semester_no ?? 1,
      ects: form.ects ?? 0,
      order_no: form.order_no ?? 0,
      is_active: form.is_active ?? true,
    };

    const created = await createUE(payload);

    onCreated(created);
    onClose();
  } catch (err) {
    setError(err instanceof Error ? err.message : "Erreur création UE");
  } finally {
    setLoading(false);
  }
}

  return (
    <Dialog
      open={open}
      onClose={loading ? undefined : resetAndClose}
      fullWidth
      maxWidth="md"
      PaperProps={{
        sx: {
          borderRadius: 4,
          overflow: "hidden",
        },
      }}
    >
      <DialogTitle
        sx={{
          px: 3,
          py: 2.5,
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "space-between",
          gap: 2,
        }}
      >
        <Box>
          <Typography variant="h6" fontWeight={800}>
            Créer une nouvelle UE
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Définis le cadre académique qui servira au rattachement du cours.
          </Typography>
        </Box>

        <Button
          type="button"
          onClick={resetAndClose}
          disabled={loading}
          sx={{ minWidth: 36 }}
        >
          ×
        </Button>
      </DialogTitle>

      <Divider />

      <DialogContent sx={{ p: 3 }}>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: { xs: "1fr", md: "1.7fr 0.9fr" },
            gap: 3,
          }}
        >
          <Box>
            <Typography
              variant="overline"
              fontWeight={800}
              color="primary"
            >
              Identification
            </Typography>

            <Box sx={{ display: "grid", gap: 2, mt: 1.5 }}>
              <TextField
                select
                label="Programme"
                value={form.program_id}
                onChange={(e) =>
                  updateField("program_id", Number(e.target.value))
                }
                fullWidth
                size="small"
              >
                <MenuItem value={1}>Infirmier (IDE)</MenuItem>
              </TextField>

              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
                  gap: 2,
                }}
              >
                <TextField
                  label="Code UE"
                  placeholder="ex: UE 2.1"
                  value={form.code}
                  onChange={(e) => updateField("code", e.target.value)}
                  fullWidth
                  size="small"
                  required
                />

                <TextField
                  label="Titre UE"
                  placeholder="ex: Biologie fondamentale"
                  value={form.title}
                  onChange={(e) => updateField("title", e.target.value)}
                  fullWidth
                  size="small"
                  required
                />
              </Box>
            </Box>

            <Box sx={{ mt: 3 }}>
              <Typography
                variant="overline"
                fontWeight={800}
                color="primary"
              >
                Paramètres académiques
              </Typography>

              <Box
                sx={{
                  display: "grid",
                  gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" },
                  gap: 2,
                  mt: 1.5,
                }}
              >
                <TextField
                  select
                  label="Année"
                  value={form.year_no}
                  onChange={(e) =>
                    updateField("year_no", Number(e.target.value))
                  }
                  size="small"
                >
                  <MenuItem value={1}>1ère année</MenuItem>
                  <MenuItem value={2}>2ème année</MenuItem>
                  <MenuItem value={3}>3ème année</MenuItem>
                </TextField>

                <TextField
                  select
                  label="Semestre"
                  value={form.semester_no}
                  onChange={(e) =>
                    updateField("semester_no", Number(e.target.value))
                  }
                  size="small"
                >
                  <MenuItem value={1}>Semestre 1 (S1)</MenuItem>
                  <MenuItem value={2}>Semestre 2 (S2)</MenuItem>
                  <MenuItem value={3}>Semestre 3 (S3)</MenuItem>
                  <MenuItem value={4}>Semestre 4 (S4)</MenuItem>
                  <MenuItem value={5}>Semestre 5 (S5)</MenuItem>
                  <MenuItem value={6}>Semestre 6 (S6)</MenuItem>
                </TextField>

                <TextField
                  label="Crédits ECTS"
                  type="number"
                  value={form.ects}
                  onChange={(e) =>
                    updateField("ects", Number(e.target.value))
                  }
                  size="small"
                  inputProps={{ min: 0, max: 60, step: 0.5 }}
                />

                <TextField
                  label="Ordre d’affichage"
                  type="number"
                  value={form.order_no}
                  onChange={(e) =>
                    updateField("order_no", Number(e.target.value))
                  }
                  size="small"
                  inputProps={{ min: 0 }}
                />
              </Box>
            </Box>

            <Box sx={{ mt: 3 }}>
              <Typography
                variant="overline"
                fontWeight={800}
                color="primary"
              >
                Informations complémentaires
              </Typography>

              <TextField
                label="Description"
                placeholder="Résumé court de l’UE..."
                value={form.description}
                onChange={(e) => updateField("description", e.target.value)}
                fullWidth
                multiline
                minRows={4}
                sx={{ mt: 1.5 }}
              />

              <FormControlLabel
                sx={{ mt: 1.5 }}
                control={
                  <Switch
                    checked={form.is_active}
                    onChange={(e) =>
                      updateField("is_active", e.target.checked)
                    }
                  />
                }
                label="UE active"
              />
            </Box>
          </Box>

          <Box>
            <Paper
              variant="outlined"
              sx={{
                p: 2,
                borderRadius: 3,
                bgcolor: "#f8fafc",
              }}
            >
              <Typography variant="overline" fontWeight={800}>
                Aperçu autocomplete
              </Typography>

              <Box
                sx={{
                  mt: 2,
                  p: 2,
                  borderRadius: 2,
                  bgcolor: "white",
                  borderLeft: "4px solid #0f172a",
                }}
              >
                <Typography fontWeight={800}>
                  [{form.code || "UE ?"}] {form.title || "Titre de l’UE"}
                </Typography>

                <Typography variant="caption" color="text.secondary">
                  Semestre {form.semester_no} · {form.ects} ECTS
                </Typography>
              </Box>

              <Typography
                variant="body2"
                color="text.secondary"
                sx={{ mt: 2, lineHeight: 1.6 }}
              >
                Cette UE sera disponible immédiatement dans la sélection du
                cours après création.
              </Typography>
            </Paper>
          </Box>
        </Box>
      </DialogContent>

      <Divider />

      <DialogActions sx={{ px: 3, py: 2 }}>
        <Button onClick={resetAndClose} disabled={loading}>
          Annuler
        </Button>

        <Button
          variant="contained"
          onClick={handleSubmit}
          disabled={loading}
          sx={{
            bgcolor: "#0f172a",
            "&:hover": { bgcolor: "#1e293b" },
          }}
        >
          {loading ? "Création..." : "Créer UE"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}