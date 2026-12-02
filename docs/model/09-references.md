# 9. Scientific references and source traceability

Every group below identifies the source of a constitutive model, numerical algorithm, or empirical parameter. Where the program combines different correlations, the combination is an **HEATREM modeling decision**, and original-source applicability to the entire geometry remains to be evaluated.

## Thermophysical properties and internal heat transfer

- **[R1]** IAPWS, *Revised Release on the IAPWS Industrial Formulation 1997 for the Thermodynamic Properties of Water and Steam*, R7-97(2012). https://www.iapws.org/relguide/IF97-Rev.html
- **[R2]** IAPWS, *Revised Release on the Surface Tension of Ordinary Water Substance*, R1-76(2014). https://www.iapws.org/
- **[R3]** F. P. Incropera, D. P. DeWitt, T. L. Bergman and A. S. Lavine, *Fundamentals of Heat and Mass Transfer*, 6th ed., Wiley, 2007, Chapter 8: fully developed laminar flow in a circular tube with uniform wall temperature ($Nu=3.66$). Same book as [R14].
- **[R4]** V. Gnielinski, *On heat transfer in tubes*, International Journal of Heat and Mass Transfer 63 (2013), 134–140. https://doi.org/10.1016/j.ijheatmasstransfer.2013.04.015

## Outer immersed coil and boiling

- **[R5]** S. W. Churchill and H. H. S. Chu, *Correlating equations for laminar and turbulent free convection from a horizontal cylinder*, International Journal of Heat and Mass Transfer 18 (1975), 1049–1053. https://doi.org/10.1016/0017-9310(75)90222-7
- **[R6]** Y.-B. Liu et al., *Transient analysis and optimization of passive residual-heat removal heat exchanger in advanced nuclear power plant*, Nuclear Science and Techniques 33 (2022), article 106, Section 2, Eqs. 4–9. https://doi.org/10.1007/s41365-022-01083-1
- **[R7]** W. M. Rohsenow, *A Method of Correlating Heat Transfer Data for Surface Boiling of Liquids*, MIT Heat Transfer Laboratory Technical Report 6627-5 (1951), published in Transactions ASME 74 (1952), 969–976. Primary report: https://dspace.mit.edu/entities/publication/faf41c6d-841c-4f95-9967-81b5b0f1cb1a . The original reports the surface–fluid-dependent $C_{sf}$.
- **[R8]** N. Zuber, *Hydrodynamic Aspects of Boiling Heat Transfer*, U.S. AEC Report AECU-4439 (1959), DOI https://doi.org/10.2172/4175511 ; primary record: https://digital.library.unt.edu/ark:/67531/metadc872491/ . This saturated-pool CHF estimate is only a diagnostic in HEATREM.

## Pool stratification and evaporation

- **[R9]** J. Cadafalch, D. Carbonell, R. Consul, R. Ruiz, *Modelling of storage tanks with immersed heat exchangers*, Solar Energy 112 (2015), 154–162. https://doi.org/10.1016/j.solener.2014.11.032. Especially Section 2.4 on mixing inverted layers.
- **[R10]** ASHRAE, *Handbook—Fundamentals*, 2025, Chapter 6, *Mass Transfer*, equations and empirical free-surface evaporation work of Shah. https://handbook.ashrae.org/handbooks/F25/SI/F25_Ch06/F25_Ch06_si.aspx
- **[R11]** E. W. Lemmon and R. T. Jacobsen, *Viscosity and Thermal Conductivity Equations for Nitrogen, Oxygen, Argon, and Air*, *International Journal of Thermophysics* **25** (2004). Sources for dry-air pure-component transport properties. https://www.nist.gov/publications/viscosity-and-thermal-conductivity-equations-nitrogen-oxygen-argon-and-air
- **[R12]** C. R. Wilke, *A Viscosity Equation for Gas Mixtures*, *Journal of Chemical Physics* **18** (1950), 517–519. Original **viscosity** mixing rule and factor. https://doi.org/10.1063/1.1747673
- **[R13]** Wassiljewa–Mason–Saxena-type **thermal conductivity** mixing rule. IDAES documentation, *Wassiljewa-Mason-Saxena Method*: https://idaes-pse.readthedocs.io/en/2.7.0/explanations/components/property_package/general/transport_properties/thermal_conductivity_wms.html
- **[R14]** F. P. Incropera, D. P. DeWitt, T. L. Bergman and A. S. Lavine, *Fundamentals of Heat and Mass Transfer*, 6th ed., Wiley, 2007, ISBN 978-0-471-45728-2, Chapters 7–9.
- **[R15]** ASTM C680-08, Eq. 28, mixed convection combination used as a documented adaptation to the free surface; *Handbook of Heat Transfer*, Eq. 4.153, for the alternative maximum rule.
- **[R16]** H. J. H. Brouwers and A. K. Chesters, *The classical film model for heat and mass transfer in evaporating and condensing systems*, International Journal of Heat and Mass Transfer 35 (1992), 1–11. https://ris.utwente.nl/ws/files/6856619/Journal5New2.pdf
- **[R17]** CIBSE, *Guide C*, 2007, Section 3.3.4.7, reference water-surface emissivity and radiative heat balance.

- **[R20]** NASA Technical Reports Server, archival report 19700003627, Table 8, *Summary of coefficients and exponents for the Rohsenow equation*. Lists measured $C_{sf}$ values for different water–metal surface finishes, including stainless steel. https://ntrs.nasa.gov/api/citations/19700003627/downloads/19700003627.pdf

- **[R21]** IAPWS R6-95(2018), *Revised Release on the IAPWS Formulation 1995 for the Thermodynamic Properties of Ordinary Water Substance for General and Scientific Use*. Provides the underlying vapor property formulation, here evaluated at a prescribed dilute reference density. https://www.iapws.org/relguide/IAPWS-95.html
- **[R22]** Idaho National Laboratory, MOOSE/Cardinal documentation, *IdealGasMixtureFluidProperties*, which explicitly distinguishes Wilke's viscosity rule from Mason–Saxena's thermal-conductivity rule with the same simplified interaction factor. https://mooseframework.inl.gov/cardinal/source/fluidproperties/IdealGasMixtureFluidProperties.html

## Free-surface evaporation alternatives

- **[R25]** C. Rohwer, *Evaporation from Free Water Surfaces*, U.S. Department of Agriculture, Technical Bulletin No. 271 (1931), Eq. (6). Source of the `rohwer` option and of the wind term in `sr` and `sr-q`.
- **[R26]** P. J. Ryan and D. R. F. Harleman, *An Analytical and Experimental Study of Transient Cooling Pond Behavior*, MIT Ralph M. Parsons Laboratory, Report No. 161 (1973). https://dspace.mit.edu/entities/publication/325aa8bf-471d-45e9-b056-c9e62588c5b3
- **[R27]** E. E. Adams, D. J. Cosler and K. R. Helfrich, *Evaporation from heated water bodies: Predicting combined forced plus free convection*, Water Resources Research 26(3) (1990), 425–435. https://doi.org/10.1029/WR026i003p00425
- **[R29]** World Meteorological Organization, *Guide to Instruments and Methods of Observation*, WMO-No. 8, Vol. I, Annex 4.B (formulae for saturation vapour pressure over water and over ice; relative humidity is defined with respect to water also below 0 °C).
- **[R28]** M. M. Shah, *Further development and verification of the model for evaporation from pools*, Science and Technology for the Built Environment 29(1) (2023), 75–85. https://doi.org/10.1080/23744731.2022.2133854 . p. 75: the water temperature used in the method is the bulk water temperature.

## Numerical methods

- **[R18]** SciPy documentation, *scipy.integrate.LSODA* and *solve_ivp*: automatic stiffness detection, Adams and BDF methods, error tolerances and event handling. https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.LSODA.html
- **[R19]** SciPy documentation, *scipy.optimize.root*, hybrid MINPACK method with scaled nonlinear residuals. https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.root.html
- **[R23]** A. C. Hindmarsh, *ODEPACK, A Systematized Collection of ODE Solvers*, IMACS Transactions on Scientific Computation 1 (1983), 55–64; the original solver family underlying SciPy LSODA, listed in the SciPy reference manual [R18].
- **[R24]** L. Petzold, *Automatic selection of methods for solving stiff and nonstiff systems of ordinary differential equations*, SIAM Journal on Scientific and Statistical Computing 4(1) (1983), 136–148. https://doi.org/10.1137/0904010

## HEATREM-specific primary sources

- **[H1]** Technical design attachment: *Allegato_Tecnico_Circuiti_v5_commenti.docx*, supplied for this project.
- **[H2]** Testoni, Bonifetto and collaborators, *HEAT REMoval (HEATREM) test facility: natural circulation loops for passive safety systems of advanced nuclear reactors*, manuscript supplied for this project.
- **[S1]** [Repository README](../../README.md); development notes (Italian) on the stratified pool and atmospheric exchange in [`archivio/documenti_sviluppo/design/`](../../archivio/documenti_sviluppo/README.md).
- **[S2]** Verification reports (earlier 8.5/6.5 m geometry): `verifica/STRATIFICAZIONE_ESITO.md`, `verifica/SCAMBI_ATMOSFERICI_ESITO.md` and `archivio/documenti_sviluppo/verifica/RIDUZIONE_STRATI_ESITO.md`.
- **[S3]** archivio/versione_precedente/INDAGINE_SCIENTIFICA_ONB.md, scientific analysis of ONB discontinuity, provenance and uncertainties.

