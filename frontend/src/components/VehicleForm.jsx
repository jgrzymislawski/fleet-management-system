function VehicleForm({
  formData,
  onChange,
  onSubmit,
  onCancel,
  submitText,
  error,
  drivers = [],
  showDrivers = true,
  companies = [],
  allowEmptyCompany = false,
  submitting = false,
}) {
  const currentYear = new Date().getFullYear();

  return (
    <form className="add-vehicle-form" onSubmit={onSubmit}>
      <div className="vehicle-form-grid">
        <div className="vehicle-form-field">
          <label htmlFor="brand">Marka *</label>
          <input
            id="brand"
            name="brand"
            type="text"
            value={formData.brand}
            onChange={onChange}
            maxLength={100}
            required
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="model">Model *</label>
          <input
            id="model"
            name="model"
            type="text"
            value={formData.model}
            onChange={onChange}
            maxLength={100}
            required
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="registration_number">Numer rejestracyjny *</label>
          <input
            id="registration_number"
            name="registration_number"
            type="text"
            value={formData.registration_number}
            onChange={onChange}
            maxLength={20}
            required
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="vin">VIN</label>
          <input
            id="vin"
            name="vin"
            type="text"
            maxLength={17}
            value={formData.vin}
            onChange={onChange}
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="year">Rok produkcji *</label>
          <input
            id="year"
            name="year"
            type="number"
            min="1900"
            max={currentYear + 1}
            value={formData.year}
            onChange={onChange}
            required
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="mileage">Przebieg *</label>
          <input
            id="mileage"
            name="mileage"
            type="number"
            min="0"
            step="1"
            value={formData.mileage}
            onChange={onChange}
            required
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="vehicle_type">Typ pojazdu *</label>
          <select
            id="vehicle_type"
            name="vehicle_type"
            value={formData.vehicle_type}
            onChange={onChange}
            required
          >
            <option value="passenger">Samochód osobowy</option>
            <option value="van">Bus / samochód dostawczy</option>
            <option value="truck">Samochód ciężarowy</option>
            <option value="special">Pojazd specjalny</option>
            <option value="other">Inny</option>
          </select>
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="fuel_type">Rodzaj paliwa</label>
          <select
            id="fuel_type"
            name="fuel_type"
            value={formData.fuel_type}
            onChange={onChange}
          >
            <option value="">Wybierz</option>
            <option value="petrol">Benzyna</option>
            <option value="diesel">Diesel</option>
            <option value="lpg">LPG</option>
            <option value="hybrid">Hybryda</option>
            <option value="electric">Elektryczny</option>
          </select>
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="status">Status *</label>
          <select
            id="status"
            name="status"
            value={formData.status}
            onChange={onChange}
            required
          >
            <option value="active">Aktywny</option>
            <option value="maintenance">W serwisie</option>
            <option value="inactive">Nieaktywny</option>
          </select>
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="company">Spółka</label>
          <select
            id="company"
            name="company"
            value={formData.company}
            onChange={onChange}
            required={!allowEmptyCompany}
          >
            {allowEmptyCompany ? (
              <option value="">Bez przypisanej spółki</option>
            ) : (
              <option value="">Wybierz spółkę</option>
            )}
            {companies.map((company) => (
              <option key={company.id} value={company.id}>
                {company.name}
              </option>
            ))}
          </select>
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="branch">Oddział</label>
          <input
            id="branch"
            name="branch"
            type="text"
            value={formData.branch || ""}
            onChange={onChange}
            maxLength={150}
            placeholder="Np. Oddział Legnica"
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="inspection_expiry_date">
            Ważność przeglądu technicznego
          </label>
          <input
            id="inspection_expiry_date"
            name="inspection_expiry_date"
            type="date"
            value={formData.inspection_expiry_date}
            onChange={onChange}
          />
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="insurance_expiry_date">Ważność polisy OC</label>
          <input
            id="insurance_expiry_date"
            name="insurance_expiry_date"
            type="date"
            value={formData.insurance_expiry_date}
            onChange={onChange}
          />
        </div>
        {showDrivers && <>
        <div className="vehicle-form-field">
          <label htmlFor="driver">Kierowca z bazy</label>
          <select
            id="driver"
            name="driver"
            value={formData.driver}
            onChange={onChange}
            disabled={Boolean(formData.driver_name)}
          >
            <option value="">Brak przypisanego kierowcy</option>
            {drivers.map((driver) => (
              <option key={driver.id} value={driver.id}>
                {driver.first_name} {driver.last_name}
              </option>
            ))}
          </select>
        </div>
        <div className="vehicle-form-field">
          <label htmlFor="driver_name">Kierowca wpisany ręcznie</label>
          <input
            id="driver_name"
            name="driver_name"
            type="text"
            maxLength={150}
            value={formData.driver_name}
            onChange={onChange}
            disabled={Boolean(formData.driver)}
            placeholder="Np. Jan Kowalski"
          />
        </div>
        </>}
      </div>
      {error && (
        <p className="add-vehicle-error" role="alert">
          {error}
        </p>
      )}
      <div className="vehicle-form-actions">
        <button
          type="button"
          className="vehicle-form-cancel"
          onClick={onCancel}
          disabled={submitting}
        >
          Anuluj
        </button>
        <button
          type="submit"
          className="vehicle-form-submit"
          disabled={submitting}
        >
          {submitting ? "Zapisywanie..." : submitText}
        </button>
      </div>
    </form>
  );
}

export default VehicleForm;
