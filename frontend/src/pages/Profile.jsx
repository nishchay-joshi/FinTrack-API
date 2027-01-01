import api from "../services/api";
import { useFetch } from "../hooks/useFetch";
import PageStatus from "../components/common/PageStatus";
import ProfileHero from "../components/profile/ProfileHero";
import ProfileStats from "../components/profile/ProfileStats";
import "../styles/profile.css";

async function fetchProfile() {
    const response = await api.get("/api/profile/");
    return response.data;
}

function Profile() {

    const { data: profile, error, reload } = useFetch(fetchProfile);

    if (!profile) {
        return <PageStatus error={error} onRetry={reload} />;
    }

    return (
        <main className="profile-page">
            <div className="profile-header">
                <div>
                    <h1>Profile</h1>
                    <p>View your account information and activity.</p>
                </div>
            </div>
            <ProfileHero profile={profile}/>
            <ProfileStats profile={profile}/>
        </main>
    );
}

export default Profile;