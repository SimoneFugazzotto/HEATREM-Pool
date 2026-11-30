# Code naming and manual notation

The English implementation uses the symbols and subscripts defined in the technical manual. Unit suffixes make executable identifiers unambiguous: `T_s_C` denotes the manual's surface temperature $T_s$, `p_a_Pa` atmospheric pressure $p_a$, and `Q_H_kW` heater power $\dot Q_H$. Array entries represent the cell/layer indices in the equations; Python names omit those mathematical indices.

Configuration values, equations, operation order, discretizations, tolerances and stopping criteria are unchanged by the language migration. User-facing text, option values, output field names and file names are now English. Update external consumers to the names below. Existing archived datasets and source copies retain their original names and values.

Pool options: `uniform`, `stratified`. Mixed-convection options: `combined`, `maximum`. Successful duration completion: `DURATION_COMPLETED`. The CSV delimiter remains `;` and encoding remains UTF-8 with BOM.

The complete public mapping is [english_names.json](review/english_names.json).

## Configuration

| Previous identifier | English identifier |
|---|---|
| `durata_ore` | `duration_h` |
| `lunghezze_serpentina_m` | `coil_lengths_m` |
| `output_ogni_s` | `output_interval_s` |
| `potenza_riscaldatore_kw` | `Q_H_kW` |
| `pressione_secondario_bar_abs` | `p_c_bar_abs` |
| `portata_kg_s` | `m_dot_kg_s` |
| `temperatura_iniziale_secondario_C` | `T_c0_C` |
| `massa_immagazzinata_rho_riferimento_C` | `T_ref_C` |
| `lunghezza_mandata_m` | `L_m_m` |
| `lunghezza_ritorno_m` | `L_r_m` |
| `lunghezza_riscaldata_m` | `L_H_m` |
| `diametro_interno_m` | `D_i_m` |
| `diametro_esterno_m` | `D_o_m` |
| `densita_parete_kg_m3` | `rho_w_kg_m3` |
| `cp_parete_J_kgK` | `cp_w_J_kgK` |
| `k_parete_W_mK` | `k_w_W_mK` |
| `piscina_lato_m` | `b_m` |
| `piscina_lungo_m` | `l_m` |
| `piscina_altezza_m` | `H_tank_m` |
| `piscina_livello_iniziale_m` | `H0_m` |
| `piscina_t0_C` | `T_p0_C` |
| `luce_fondo_m` | `z_b_m` |
| `modello_piscina` | `pool_model` |
| `n_strati_sotto_serpentina` | `N_b` |
| `n_strati_sopra_serpentina` | `N_u` |
| `passo_stratificazione_s` | `dt_strat_max_s` |
| `aria_t_C` | `T_a_C` |
| `umidita_relativa` | `relative_humidity` |
| `vento_a_03m_m_s` | `u_m_s` |
| `pressione_atm_Pa` | `p_a_Pa` |
| `lunghezza_superficie_vento_m` | `L_f_m` |
| `modello_convezione_mista` | `mixed_convection_model` |
| `temperatura_radiativa_C` | `T_r_C` |
| `emissivita_acqua` | `epsilon` |
| `csf_rohsenow` | `C_sf` |
| `rohsenow_n` | `n_R` |
| `margine_pool_sat_K` | `pool_saturation_margin_K` |
| `n_celle_mandata` | `N_m` |
| `n_celle_serpentina` | `N_s` |
| `n_celle_ritorno` | `N_r` |
| `passo_tabella_proprieta_C` | `property_table_step_C` |
| `rtol` | `rtol` |
| `atol_entalpia_Jkg` | `atol_h_Jkg` |
| `atol_parete_K` | `atol_Tw_K` |
| `max_passo_s` | `dt_max_s` |

## Solver results

| Previous identifier | English identifier |
|---|---|
| `L` | `L` |
| `tempo_s` | `time_s` |
| `T_circuito_C` | `T_c_C` |
| `T_piscina_C` | `T_p_C` |
| `massa_piscina_kg` | `M_p_kg` |
| `livello_m` | `H_m` |
| `modello_piscina` | `pool_model` |
| `T_strati_C` | `T_layers_C` |
| `T_superficie_C` | `T_s_C` |
| `T_fascia_tubi_C` | `T_b_C` |
| `massa_strati_kg` | `M_layers_kg` |
| `entalpia_strati_Jkg` | `h_layers_Jkg` |
| `quote_strati_m` | `z_faces_m` |
| `indice_strato_tubi` | `tube_layer_index` |
| `E_piscina_J` | `E_p_J` |
| `residuo_massa_kg` | `R_M_kg` |
| `Q_miscelamento_W` | `Phi_mix_W` |
| `Q_conduzione_strati_W` | `Phi_cond_W` |
| `portate_interne_kg_s` | `F_kg_s` |
| `n_valutazioni` | `n_evaluations` |
| `evaporata_kg` | `M_ev_kg` |
| `E_evaporazione_J` | `E_v_J` |
| `E_convezione_J` | `E_conv_J` |
| `E_irraggiamento_J` | `E_rad_J` |
| `Q_evaporazione_W` | `Q_v_W` |
| `portata_evaporata_kg_s` | `m_dot_ev_kg_s` |
| `Q_convezione_W` | `Q_conv_W` |
| `Q_irraggiamento_W` | `Q_rad_W` |
| `h_naturale_W_m2K` | `h_n_W_m2K` |
| `h_forzata_W_m2K` | `h_f_W_m2K` |
| `h0_superficie_W_m2K` | `h0_W_m2K` |
| `h_superficie_W_m2K` | `h_eff_W_m2K` |
| `phi_ackermann` | `phi` |
| `fattore_ackermann` | `F_A` |
| `Ra_superficie` | `Ra_n` |
| `Re_superficie` | `Re_f` |
| `modello_convezione_mista` | `mixed_convection_model` |
| `vento_a_03m_m_s` | `u_m_s` |
| `Q_piscina_W` | `Q_p_W` |
| `Q_fluido_W` | `Q_i_W` |
| `Q_accumulo_W` | `Q_w_storage_W` |
| `E_parete_J` | `E_w_J` |
| `residuo_J` | `R_E_J` |
| `x_m` | `x_m` |
| `T_serpentina_C` | `T_coil_C` |
| `T_parete_interna_C` | `T_w_i_C` |
| `T_parete_esterna_C` | `T_w_o_C` |
| `q_lineare_W_m` | `q_line_W_m` |
| `extra_W_m` | `extra_W_m` |
| `regime` | `onb_active` |
| `lunghezza_ONB_m` | `onb_length_m` |
| `T_ONB_C` | `T_ONB_C` |
| `rapporto_CHF` | `chi_CHF` |
| `ingresso_C` | `inlet_C` |
| `uscita_C` | `outlet_C` |
| `evento` | `event` |
| `avvisi` | `warnings` |

## Functions

| Previous identifier | English identifier |
|---|---|
| `temperatura_saturazione` | `saturation_temperature` |
| `acqua` | `liquid_water` |
| `saturazione` | `saturation_state` |
| `vapore` | `vapor` |
| `soglia_onb` | `onb_threshold` |
| `scambio_esterno` | `external_heat_transfer` |
| `evaporazione` | `evaporation` |
| `densita_aria_umida` | `moist_air_density` |
| `proprieta_aria_umida` | `moist_air_properties` |
| `tabella_aria` | `air_property_table` |
| `combina_convezione` | `combine_convection` |
| `fattore_ackermann` | `F_A` |
| `scambi_atmosfera` | `atmospheric_heat_transfer` |
| `prepara_piscina` | `prepare_pool` |
| `geometria` | `geometry` |
| `trasporto` | `transport` |
| `gruppi_invertiti` | `inverted_groups` |
| `passo_implicito` | `implicit_step` |
| `integra_strati` | `integrate_layers` |
| `controlla_input` | `validate_input` |
| `simula` | `simulate` |
| `scrivi_csv` | `write_csv` |
| `esporta` | `export` |
| `grafici` | `plots` |

## Renamed files

| Previous identifier | English identifier |
|---|---|
| `piscina.py` | `pool.py` |
| `avvia_windows.bat` | `run_windows.bat` |
| `verifica/confronta.py` | `verifica/compare_legacy.py` |
| `verifica/confronto_livello.py` | `verifica/compare_level.py` |
| `verifica/prima_dopo.py` | `verifica/before_after.py` |
| `verifica/rapporto_stratificazione.py` | `verifica/stratification_report.py` |
| `verifica/riduzione_strati.py` | `verifica/layer_reduction.py` |
| `verifica/scambi_atmosferici.py` | `verifica/atmospheric_exchange.py` |
| `verifica/stratificazione.py` | `verifica/stratification.py` |
