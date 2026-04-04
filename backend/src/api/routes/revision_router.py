from fastapi import APIRouter
from schema.revision_schema import (SrsReviewBulkResponseOut, SrsReviewResponseOut, SheetPublishOut, FlashcardsDueOut, SrsStatsOut ,
GamificationProfileOut, LeaderboardOut, SessionAnswerOut, SessionStartOut, SessionRevealOut, 
SessionAbortOut, SessionGetOut, SessionHistoryOut, SessionActiveOut, FavoriteToggleOut, FavoritesListOut )

from schema.revision_shearch_schema import RevisionSearchGroupedOut
from schema.revision_library import (
    LibraryListOut, LibraryOverviewOut , SheetViewOut, LibraryPreferencesOut,
    SavedLibraryViewOut, SavedLibraryViewIn, SavedLibraryViewListOut, SavedLibraryViewPatchIn ,
    LibraryGroupedListOut, RelatedSheetOut, RecentlyViewedRelatedOut
)


from api.controller.revision_controller import(
    create_sheet,
    list_sheets,
    get_sheet,
    get_sheet_full,
    render_sheet,
    update_sheet,
    delete_sheet,
    add_asset,
    list_items,
    delete_item,
    add_item,
    list_assets,
    delete_asset,
    render_sheet_pages,
    reorder_sheet_items,
    bulk_update_sheet_items,
    generate_flashcards,
    purge_flashcards,
    regenerate_flashcards,
    list_generated_flashcards,
    flashcards_due_me,
    get_flashcard_by_id,
    publish_sheet,
    add_favorite,
    remove_favorite,
    list_favorites,
    get_favorites_scope
)

from api.controller.revision_srs_controller import (
    create_flashcard,
    list_flashcards,
    update_flashcard,
    delete_flashcard,
    srs_due,
    srs_review,
    srs_stats,
    srs_init,
    srs_review_bulk
)

from api.controller.gamification_controller import (
    gamification_me, gamification_leaderboard
)


from api.controller.flashcards_controller import (
    flashcard_reveal
)

from api.controller.srs_progress_controller import (
    srs_today
)

from api.controller.Revision_Tag_controller import (
    list_tags , get_tags_stats, rename_tag, merge_tags, remove_tag ,suggest_tags
)

from schema.revision_schema import (
    FlashcardRevealOut, SrsTodayOut, EventsMeOut, SessionSummaryOut, SessionCompleteOut,
    RevisionSearchOut, SheetTagsOut, TagSuggestOut, SearchScopeOut 
)

from schema.revision_collection import (
    CollectionIn, CollectionPatchIn, CollectionItemAddIn,
    CollectionOut, CollectionListOut, CollectionDetailOut,
    CollectionItemAddOut, DeleteOut, CollectionOverviewOut, CollectionDuplicateOut
)

from schema.Tags_Schema import (
    TagListItemOut, TagsListOut, TagsStatsOut, RenameTagOut,MergeTagsOut, RemoveTagOut
)

from api.controller.events_controller import(
    events_me
)

from api.controller.srs_session_controller import (
    srs_session_start, srs_session_answer, srs_session_reveal, srs_session_active,
    srs_session_abort, srs_session_get, srs_sessions_history, srs_session_resume,
    srs_session_summary, srs_session_complete
)

from api.controller.Revision_search_controller import (
    search_revision, update_sheet_tags, get_revision_search_scope,
    search_revision_grouped
)

from api.controller.Revision_Fav_controller import (
    get_library_overview, get_library_favorites, get_library_published,
    mark_sheet_viewed, get_library_recent, get_library_preferences, put_library_preferences,
    create_saved_library_view, list_saved_library_views, get_saved_library_view, patch_saved_library_view, delete_saved_library_view ,
    create_collection, list_collection, get_collection, patch_collection, remove_collection_item, add_collection_item, delete_collection,
    get_library_favorites_grouped, get_library_published_grouped, get_library_recent_grouped,
    get_recently_viewed_related, get_collection_overview, duplicate_collection 
)


router = APIRouter(prefix="/revision"  , tags=["revision"])


router.post("/sheets")(create_sheet)
router.get("/sheets")(list_sheets)
router.get("/sheets/{sheet_id}")(get_sheet)
router.get("/sheets/{sheet_id}/full")(get_sheet_full)
router.get("/sheets/{sheet_id}/render")(render_sheet)
router.get("/sheets/{sheet_id}/render/pages")(render_sheet_pages)
router.patch("/sheets/{sheet_id}")(update_sheet)
router.delete("/sheets/{sheet_id}")(delete_sheet)


router.post("/items")(add_item)
router.get("/sheets/{sheet_id}/items")(list_items)
router.delete("/items/{item_id}")(delete_item)

router.post("/assets")(add_asset)
router.get("/sheets/{sheet_id}/assets")(list_assets)
router.delete("/assets/{asset_id}")(delete_asset)
router.patch("/sheets/{sheet_id}/items/reorder")(reorder_sheet_items)
router.patch("/sheets/{sheet_id}/items/bulk")(bulk_update_sheet_items)
router.post("/sheets/{sheet_id}/publish", response_model=SheetPublishOut)(publish_sheet)

router.post("/flashcards/regenerate")(regenerate_flashcards)
router.post("/flashcards/generate")(generate_flashcards)
router.post("/flashcards")(create_flashcard)
router.post("/flashcards/{flashcard_id}/reveal", response_model=FlashcardRevealOut)(flashcard_reveal)
router.get("/flashcards")(list_flashcards)
router.get("/flashcards/due", response_model=FlashcardsDueOut)(flashcards_due_me)
router.get("/flashcards/generated")(list_generated_flashcards)
router.get("/flashcards/{flashcard_id}")(get_flashcard_by_id)
router.patch("/flashcards/{flashcard_id}")(update_flashcard)
router.delete("/flaschcards/{fashcard_id}")(delete_flashcard)
router.delete("/flashcards/generated")(purge_flashcards)



router.get("/srs/due")(srs_due)
router.post("/srs/review", response_model=SrsReviewResponseOut)(srs_review)
router.get("/srs/stats", response_model=SrsStatsOut)(srs_stats)
router.get("/srs/today", response_model=SrsTodayOut)(srs_today)
router.post("/flashcards/srs/init")(srs_init)
router.post("/srs/review/bulk", response_model=SrsReviewBulkResponseOut)(srs_review_bulk)

router.get("/gamification/me", response_model=GamificationProfileOut)(gamification_me)
router.get("/gamification/leaderboard", response_model=LeaderboardOut)(gamification_leaderboard)


router.get("/events/me", response_model=EventsMeOut)(events_me)

router.post("/sessions/start", response_model=SessionGetOut)(srs_session_start)
router.post("/sessions/active", response_model=SessionActiveOut)(srs_session_active)
router.post("/sessions/{session_id}/resume", response_model=SessionGetOut)(srs_session_resume)
router.post("/sessions/{session_id}/reveal", response_model=SessionRevealOut)(srs_session_reveal)
router.post("/sessions/{session_id}/answer", response_model=SessionAnswerOut)(srs_session_answer)
router.post("/sessions/{session_id}/abort", response_model=SessionAbortOut)(srs_session_abort)
router.post("/sessions/{session_id}/complete", response_model=SessionCompleteOut)(srs_session_complete)
router.get("/sessions/{session_id}", response_model=SessionGetOut)(srs_session_get)
router.get("/sessions/{session_id}/summary", response_model=SessionSummaryOut)(srs_session_summary)
router.get("/sessions/history", response_model=SessionHistoryOut)(srs_sessions_history)

router.get("/search", response_model=RevisionSearchOut)(search_revision)
router.get("/tags", response_model=TagsListOut)(list_tags)
router.get("/tags/stats", response_model=TagsStatsOut)(get_tags_stats)
router.post("/tags/rename", response_model=RenameTagOut)(rename_tag)
router.post("/tags/merge", response_model=MergeTagsOut)(merge_tags)
router.post("/tags/remove", response_model=RemoveTagOut)(remove_tag)
router.patch("/sheets/{sheet_id}/tags", response_model=SheetTagsOut)(update_sheet_tags)


router.get("/tags/suggest", response_model=TagSuggestOut)(suggest_tags)
router.get("/search/scope", response_model=SearchScopeOut)(get_revision_search_scope)
router.get("/search/grouped", response_model=RevisionSearchGroupedOut)(search_revision_grouped)

router.post("/sheets/{sheet_id}/favorite", response_model=FavoriteToggleOut)(add_favorite)
router.delete("/sheets/{sheet_id}/favorite", response_model=FavoriteToggleOut)(remove_favorite)
router.get("/favorites", response_model=FavoritesListOut)(list_favorites)


router.get("/favorites/scope" , response_model=SearchScopeOut)(get_favorites_scope)
router.get("/library/overview", response_model=LibraryOverviewOut)(get_library_overview)
router.get("/library/favorites", response_model=LibraryListOut)(get_library_favorites)
router.get("/library/published", response_model=LibraryListOut)(get_library_published)
router.post("/sheets/{sheet_id}/view", response_model=SheetViewOut)(mark_sheet_viewed)
router.get("/library/recent", response_model=LibraryListOut)(get_library_recent)
router.get("/library/preferences", response_model=LibraryPreferencesOut)(get_library_preferences)
router.put("/library/preferences", response_model=LibraryPreferencesOut)(put_library_preferences)

router.post("/library/saved-views", response_model=SavedLibraryViewOut)(create_saved_library_view)
router.get("/library/saved-views", response_model=SavedLibraryViewListOut)(list_saved_library_views)
router.get("/library/saved-views/{view_id}", response_model=SavedLibraryViewOut)(get_saved_library_view)
router.get("/library/favorites/grouped", response_model=LibraryGroupedListOut)(get_library_favorites_grouped)
router.get("/library/published/grouped", response_model=LibraryGroupedListOut)(get_library_published_grouped)
router.get("/library/recent/grouped", response_model=LibraryGroupedListOut)(get_library_recent_grouped)
router.patch("/library/saved-views/{view_id}", response_model=SavedLibraryViewOut)(patch_saved_library_view)
router.delete("/library/saved-views/{view_id}")(delete_saved_library_view)

router.post("/collections", response_model=CollectionOut)(create_collection)

router.get("/collections", response_model=CollectionListOut)(list_collection)
router.get("/collections/{collection_id}/overview", response_model=CollectionOverviewOut)(get_collection_overview)
router.get("/collections/{collection_id}", response_model=CollectionDetailOut)(get_collection)
router.patch("/collections/{collection_id}", response_model=CollectionOut)(patch_collection)
router.delete("/collections/{collection_id}", response_model=DeleteOut)(delete_collection)
router.post("/collections/{collection_id}/duplicate", response_model=CollectionDuplicateOut)(duplicate_collection)
router.post("/collections/{collection_id}/items", response_model=CollectionItemAddOut)(add_collection_item)
router.delete("/collections/{collection_id}/items/{sheet_id}", response_model=DeleteOut)(remove_collection_item)

router.get("/recently_viewed/{sheet_id}/related", response_model=RecentlyViewedRelatedOut)(get_recently_viewed_related)