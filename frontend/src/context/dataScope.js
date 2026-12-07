export const canViewDrivers = (user) => Boolean(user && (user.role === "admin" || user.driver_access === "all"));
export const canViewMedicalDates = (user) => canViewDrivers(user) && Boolean(user.role === "admin" || user.can_view_medical_dates);
