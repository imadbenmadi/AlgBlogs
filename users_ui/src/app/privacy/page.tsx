export default function PrivacyPage() {
    return (
        <div className="container-app py-10">
            <div className="card card-pad">
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Privacy Policy</h1>
                <p className="mt-3 text-gray-600 dark:text-gray-400">
                    This is a lightweight privacy overview for the demo. Production deployments
                    should replace this with a jurisdiction-appropriate policy.
                </p>

                <div className="mt-6 space-y-4 text-gray-700 dark:text-gray-300">
                    <p>
                        <span className="font-medium">Account data:</span> we store basic account
                        identifiers and profile preferences to operate the service.
                    </p>
                    <p>
                        <span className="font-medium">Analytics events:</span>
                        product events may be collected to improve reliability and user experience.
                    </p>
                    <p>
                        <span className="font-medium">Data retention:</span>
                        retention policies depend on the environment and infrastructure
                        configuration.
                    </p>
                </div>
            </div>
        </div>
    );
}
