import { useEffect, useMemo, useState } from "react";
import { listCourseTags, type CourseTagItemApi } from "../api/courses.api";
import { listUEs, type UEItemApi } from "../api/ue.api";

interface UseCourseCreateReferencesResult{
    ueOptions: UEItemApi[];
    tagOptions: CourseTagItemApi[];
    loading: boolean;
    error: string | null;
    refresh: () => Promise<void>;
}

export function useCourseCreateReferences(): UseCourseCreateReferencesResult{
const[ueOptions, setUeOptions] = useState<UEItemApi[]>([])
const[tagOptions, setTagOptions ] = useState<CourseTagItemApi[]>([]);
const [loading, setLoading] = useState(true);
const [error, setError ] = useState<string | null>(null)


async function loadReferences(){
    try{
        setLoading(true)
        setError(null)

        const [uesResponse, tagsResponse ] = await Promise.all([
            listUEs({
            page: 1,
            pageSize: 100,
            isActive: true,
            }),
            listCourseTags(),
        ])

        setUeOptions(uesResponse.items ?? [])
        setTagOptions(tagsResponse.items ?? []);

    } catch(err){
        setError(
            err instanceof Error
            ? err.message
            : "Impossible de charger les references du formulaire"
        );
    } finally{
        setLoading(false)
    }
}

useEffect(() => {
    void loadReferences();
},[])

return useMemo(
    () => ({
        ueOptions,
        tagOptions,
        loading,
        error,
        refresh: loadReferences
    }),
    [ueOptions, tagOptions, loading, error]
)
}