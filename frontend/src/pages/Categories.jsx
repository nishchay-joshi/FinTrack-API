import { useState } from "react";
import api, { getErrorMessage } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import PageStatus from "../components/common/PageStatus";
import CategoryGrid from "../components/categories/CategoryGrid.jsx";
import CategoryModal from "../components/modals/CategoryModal";
import "../styles/categories.css";

async function fetchCategories() {
    const response = await api.get("/api/category/");
    return response.data;
}

function Categories() {

    const { data: categories, error, reload } = useFetch(fetchCategories);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [selectedCategory, setSelectedCategory] = useState(null);

    async function handleDelete(categoryId) {

        const confirmed = window.confirm("Are you sure you want to delete this category?");

        if (!confirmed) return;

        try {
            await api.delete(`/api/category/${categoryId}`);
            reload();
        } catch (error) {
            console.error(error);
            alert(getErrorMessage(error));
        }
    }

    return (
        <div className="categories-page">
            <div className="categories-header">
                <div>
                    <h1>Categories</h1>
                    <p>
                        Organize your transactions better.
                    </p>
                </div>
                <button
                    className="add-category-button"
                    onClick={() => {
                        setSelectedCategory(null);
                        setIsModalOpen(true);
                    }}
                >
                    + Add Category
                </button>
            </div>
            {!categories || error ? (
                <PageStatus error={error} onRetry={reload} />
            ) : (
                <CategoryGrid
                    categories={categories}
                    onEdit={(category) => {
                        setSelectedCategory(category);
                        setIsModalOpen(true);
                    }}
                    onDelete={handleDelete}
                />
            )}
            {isModalOpen && (
                <CategoryModal
                    category={selectedCategory}
                    onClose={() => setIsModalOpen(false)}
                    onSuccess={reload}
                />
            )}
        </div>
    );
}

export default Categories;