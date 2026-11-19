# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    @api.model
    def _lang_get(self):
        return self.env['res.lang'].get_installed()

    private_street = fields.Char(string="Private Street", groups=False)
    private_street2 = fields.Char(string="Private Street2", groups=False)
    private_city = fields.Char(string="Private City", groups=False)
    private_state_id = fields.Many2one(
        "res.country.state", string="Private State",
        domain="[('country_id', '=?', private_country_id)]",
        groups=False)
    private_zip = fields.Char(string="Private Zip", groups=False)
    private_country_id = fields.Many2one("res.country", string="Private Country", groups=False)
    private_phone = fields.Char(string="Private Phone", groups=False)
    private_email = fields.Char(string="Private Email", groups=False)
    lang = fields.Selection(selection=_lang_get, string="Lang", groups=False)
    country_id = fields.Many2one(
        'res.country', 'Nationality (Country)', groups=False, tracking=True)
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other')
    ], groups=False, tracking=True)
    marital = fields.Selection([
        ('single', 'Single'),
        ('married', 'Married'),
        ('cohabitant', 'Legal Cohabitant'),
        ('widower', 'Widower'),
        ('divorced', 'Divorced')
    ], string='Marital Status', groups=False, default='single', tracking=True)
    spouse_complete_name = fields.Char(string="Spouse Complete Name", groups=False, tracking=True)
    spouse_birthdate = fields.Date(string="Spouse Birthdate", groups=False, tracking=True)
    children = fields.Integer(string='Number of Dependent Children', groups=False, tracking=True)
    place_of_birth = fields.Char('Place of Birth', groups=False, tracking=True)
    country_of_birth = fields.Many2one('res.country', string="Country of Birth", groups=False, tracking=True)
    birthday = fields.Date('Date of Birth', groups=False, tracking=True)
    ssnid = fields.Char('SSN No', help='Social Security Number', groups=False, tracking=True)
    sinid = fields.Char('SIN No', help='Social Insurance Number', groups=False, tracking=True)
    identification_id = fields.Char(string='Identification No', groups=False, tracking=True)
    passport_id = fields.Char('Passport No', groups=False, tracking=True)
    permit_no = fields.Char('Work Permit No', groups=False, tracking=True)
    visa_no = fields.Char('Visa No', groups=False, tracking=True)
    visa_expire = fields.Date('Visa Expiration Date', groups=False, tracking=True)
    work_permit_expiration_date = fields.Date('Work Permit Expiration Date', groups=False, tracking=True)
    has_work_permit = fields.Binary(string="Work Permit", groups=False)
    work_permit_scheduled_activity = fields.Boolean(default=False, groups=False)
    work_permit_name = fields.Char('work_permit_name', compute='_compute_work_permit_name')
    additional_note = fields.Text(string='Additional Note', groups=False, tracking=True)
    certificate = fields.Selection([
        ('graduate', 'Graduate'),
        ('bachelor', 'Bachelor'),
        ('master', 'Master'),
        ('doctor', 'Doctor'),
        ('other', 'Other'),
    ], 'Certificate Level', default='other', groups=False, tracking=True)
    study_field = fields.Char("Field of Study", groups=False, tracking=True)
    study_school = fields.Char("School", groups=False, tracking=True)
    emergency_contact = fields.Char("Contact Name", groups=False, tracking=True)
    emergency_phone = fields.Char("Contact Phone", groups=False, tracking=True)
    km_home_work = fields.Integer(string="Home-Work Distance", groups=False, tracking=True)
    employee_type = fields.Selection([
            ('employee', 'Employee'),
            ('student', 'Student'),
            ('trainee', 'Trainee'),
            ('contractor', 'Contractor'),
            ('freelance', 'Freelancer'),
        ], string='Employee Type', default='employee', required=True, groups=False,
        help="The employee type. Although the primary purpose may seem to categorize employees, this field has also an impact in the Contract History. Only Employee type is supposed to be under contract and will have a Contract History.")
    category_ids = fields.Many2many(
        'hr.employee.category', 'employee_category_rel',
        'employee_id', 'category_id', groups=False,
        string='Tags')
    notes = fields.Text('Notes', groups=False)
    barcode = fields.Char(string="Badge ID", help="ID used for employee identification.", groups=False, copy=False)
    pin = fields.Char(string="PIN", groups=False, copy=False,
        help="PIN used to Check In/Out in the Kiosk Mode of the Attendance application (if enabled in Configuration) and to change the cashier in the Point of Sale application.")
    departure_reason_id = fields.Many2one("hr.departure.reason", string="Departure Reason", groups=False,
                                          copy=False, tracking=True, ondelete='restrict')
    departure_description = fields.Html(string="Additional Information", groups=False, copy=False)
    departure_date = fields.Date(string="Departure Date", groups=False, copy=False, tracking=True)
    message_main_attachment_id = fields.Many2one(groups=False)
    id_card = fields.Binary(string="ID Card Copy", groups=False)
    driving_license = fields.Binary(string="Driving License", groups=False)
    private_car_plate = fields.Char(groups=False, help="If you have more than one car, just separate the plates by a space.")
    is_scholarship_staff = fields.Boolean('Staff of Scholarship Student ?')

    x_studio_passport_expiration_date = fields.Date(string='Passport Expiration Date')
    x_studio_field_doyUi = fields.Many2one('res.partner.bank', string='Bank 1')
    x_studio_bank_2 = fields.Many2one('res.partner.bank', string='Bank 2')
    x_studio_bank_3 = fields.Many2one('res.partner.bank', string='Bank 3')
    x_studio_social_security_number = fields.Char(string='Social Security Number')
    x_studio_preferred_name = fields.Char(string='Preferred Name')
    x_studio_t = fields.Boolean(string='t')
    x_studio_private_address = fields.Char(string='Private Address')
    x_studio_private_email = fields.Char(string='Private Email')
    x_studio_private_phone = fields.Char(string='Private Phone')
    x_studio_employee_staff_id = fields.Char(string='Employee Staff ID')
    x_studio_field_T5qmH = fields.Many2one('account.analytic.account')
    x_studio_is_manager = fields.Boolean(string='Is Manager')
    x_studio_joining_date = fields.Date(string='Joining Date')
    x_studio_emergency_email = fields.Char(string='Emergency Email')
    x_studio_field_SGtKq = fields.Many2one('res.partner.bank')
    x_studio_spouse_has_taxable_income = fields.Selection(
        [('Yes', 'Yes'), ('No', 'No')],
        string='Spouse has taxable income',
    )
    x_studio_spouse_income = fields.Float(string='Spouse Income')
    x_studio_registered_child = fields.Integer(string='Registered Child')
    x_studio_registered_parent = fields.Float(string='Registered Parent')
    x_studio_parent_name = fields.Char(string='Parent Name')
    x_studio_mailing_address = fields.Char(string='Mailing Address')
    x_studio_personnel_tax_id = fields.Char(string='Personnel tax ID')
    x_studio_teaching_certificatelicense = fields.Char(string='Teaching Certificate/License')
    x_studio_teaching_certificatelicense_expiry_date = fields.Date(string='Teaching Certificate/License Expiry Date')
    x_studio_field_uyJCD = fields.Many2one('res.country.state')
    x_studio_termination_date = fields.Date(string='Termination Date')
    x_studio_status_of_the_contract = fields.Char(string='Status of the contract')
    x_studio_date = fields.Date(string='Date')
