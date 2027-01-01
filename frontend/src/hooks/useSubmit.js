import { useState } from "react";
import { getErrorMessage } from "../services/api";

// Tracks the progress and error message of a form submission.
export function useSubmit() {
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");

    async function submit(action) {
        setSaving(true);
        setError("");

        try {
            await action();
        } catch (error) {
            console.error(error);
            setError(getErrorMessage(error));
        } finally {
            setSaving(false);
        }
    }

    return { saving, error, setError, submit };
}
