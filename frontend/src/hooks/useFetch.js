import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../services/api";

// Loads data when the component mounts and whenever `fetcher` changes.
// `fetcher` must keep the same identity between renders: define it outside
// the component or wrap it in useCallback.
export function useFetch(fetcher) {
    const [state, setState] = useState({ data: null, error: "" });
    const [version, setVersion] = useState(0);

    useEffect(() => {
        let active = true;

        async function load() {
            try {
                const data = await fetcher();
                if (active) setState({ data, error: "" });
            } catch (error) {
                console.error(error);
                if (active) {
                    setState((previous) => ({
                        ...previous,
                        error: getErrorMessage(error),
                    }));
                }
            }
        }

        load();

        return () => {
            active = false;
        };
    }, [fetcher, version]);

    const reload = useCallback(() => {
        setState((previous) => ({ ...previous, error: "" }));
        setVersion((previous) => previous + 1);
    }, []);

    return { ...state, reload };
}
