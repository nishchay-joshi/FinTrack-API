import { useState } from "react";
import api from "../../services/api";
import { useSubmit } from "../../hooks/useSubmit";
import {
    CATEGORY_ICONS,
    CATEGORY_ICON_OPTIONS,
    CATEGORY_COLORS,
} from "../../utils/categoryOptions.js";
import "../../styles/modal.css";

function CategoryModal({
    onClose,
    onSuccess,
    category = null,
}) {

    const [name, setName] = useState(category?.name ?? "");
    const [icon, setIcon] = useState(category?.icon ?? "Tag");
    const [color, setColor] = useState(category?.color ?? "gray");
    const { saving, error, submit } = useSubmit();

    function handleSubmit(event) {
        event.preventDefault();

        const payload = { name, icon, color };

        submit(async () => {
            if (category) {
                await api.patch(`/api/category/${category.id}`, payload);
            } else {
                await api.post("/api/category/", payload);
            }
            onSuccess();
            onClose();
        });
    }

    return (
        <div
            className="modal-overlay"
            onClick={onClose}
        >
            <div
                className="modal category-modal"
                onClick={(event) => event.stopPropagation()}
            >
                <h2>
                    {category
                        ? "Edit Category"
                        : "New Category"}
                </h2>
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>
                            Category Name
                        </label>
                        <input
                            type="text"
                            value={name}
                            placeholder="Food"
                            onChange={(event) =>
                                setName(event.target.value)
                            }
                            maxLength={50}
                            required
                        />
                    </div>
                    <div className="form-group">
                        <label>
                            Choose Icon
                        </label>
                        <div className="icon-picker">
                            {CATEGORY_ICON_OPTIONS.map((iconName) => {
                                const Icon = CATEGORY_ICONS[iconName];
                                return (
                                    <button
                                        key={iconName}
                                        type="button"
                                        className={
                                            icon === iconName
                                                ? "icon-option active"
                                                : "icon-option"
                                        }
                                        onClick={() => setIcon(iconName)}
                                    >
                                        <Icon size={20} />
                                    </button>
                                );
                            })}
                        </div>
                    </div>
                    <div className="form-group">
                        <label>
                            Choose Color
                        </label>
                        <div className="color-picker">
                            {CATEGORY_COLORS.map((item) => (
                                <button
                                    key={item}
                                    type="button"
                                    className={
                                        color === item
                                            ? "color-option active"
                                            : "color-option"
                                    }
                                    style={{backgroundColor: item}}
                                    onClick={() => setColor(item)}
                                />
                            ))}
                        </div>
                    </div>
                    {error && <p className="form-error" role="alert">{error}</p>}
                    <div className="modal-actions">
                        <button
                            type="button"
                            className="secondary-btn"
                            onClick={onClose}
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            className="primary-btn"
                            disabled={saving}
                        >
                            {saving
                                ? "Saving..."
                                : category
                                    ? "Save Changes"
                                    : "Create Category"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

export default CategoryModal;