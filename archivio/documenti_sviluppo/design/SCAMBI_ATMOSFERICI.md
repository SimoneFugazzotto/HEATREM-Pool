# Scambi della superficie libera con l'ambiente

> Nota storica (30 novembre 2026). Questa nota descrive la fase con piscina
> uniforme e nomi italiani dei parametri. Il modello attuale (piscina
> stratificata, leggi di evaporazione selezionabili, Shah di default, nomi
> inglesi) e descritto nel [capitolo 6 del manuale](../model/06-atmosphere.md).

La piscina resta uniforme: Ts = T_piscina. La superficie e esposta, senza
schermatura del bordo. La serpentina resta nel piano orizzontale, con luce
inferiore di 5 cm. Questa modifica aggiunge convezione sensibile e
irraggiamento; stratificazione e trasporto delle bolle restano passi successivi.

## Parametri e scelta del modello

In `config.py`:

```python
modello_convezione_mista = 'combinata'  # oppure 'massimo'
lunghezza_superficie_vento_m = piscina_lungo_m
temperatura_radiativa_C = 20.0
emissivita_acqua = 0.96
```

Il vento di `vento_a_03m_m_s` e assunto uniforme sulla superficie. La lunghezza
percorsa dal vento vale inizialmente 4 m; per vento lungo l'altro lato usare 2 m.
La temperatura radiativa e un dato indipendente dalla temperatura dell'aria:
20 C e il riferimento iniziale, non una previsione della temperatura del cielo.
Non sono inclusi sole, conduzione attraverso fondo/pareti e riparo dal vento.

## Equazioni implementate

Tutte le temperature nelle potenze radiative e nelle densita sono in kelvin.
Le potenze sono positive uscenti dalla piscina; con ambiente piu caldo possono
diventare negative. A = lato * lungo; P = 2*(lato + lungo).

1. **Evaporazione:** resta la funzione Shah precedente, incluso il suo massimo
   fra contributi naturale e forzato. Restituisce m_ev [kg/s] e h_v [J/kg].
   Non applico una seconda correzione di Stefan al flusso di massa.
2. **Densita:** rho = (p-pv)/(287.05*T) + pv/(461.526*T).
   Alla superficie pv = p_sat(Ts); nell'ambiente pv = UR*p_sat(Ta).
   Questa e la densita totale della miscela. La densita della sola aria secca
   nella correlazione di Shah rimane quella originale.
3. **Film:** Tf = (Ts+Ta)/2, pv_f = (pv_s+pv_a)/2. Le proprieta sono tabulate
   con lo stesso passo delle proprieta dell'acqua e interpolate linearmente.
   Aria pura: formulazione di Lemmon nella libreria `iapws.humidAir.Air`.
   Vapore puro: IAPWS95 nel limite diluito, rho = 1e-6 kg/m3.
   cp_m = somma(Y_i*cp_i); viscosita con Wilke e conducibilita con
   Wassiljewa-Mason-Saxena, usando la stessa funzione Phi_ij:

   ```text
   Phi_ij = [1 + sqrt(mu_i/mu_j)*(M_j/M_i)^(1/4)]^2 / sqrt[8*(1+M_i/M_j)]
   mu_m = somma_i[x_i*mu_i / somma_j(x_j*Phi_ij)]
   k_m  = somma_i[x_i*k_i  / somma_j(x_j*Phi_ij)]
   ```

   x sono frazioni molari, Y frazioni massiche. Il film e una miscela gassosa
   a composizione assegnata: la formazione di nebbia non viene risolta.
4. **Convezione naturale:** Ln = A/P, nu = mu/rho_f, alpha = k/(rho_f*cp).

   ```text
   Ra = g*Ln^3*abs(rho_a-rho_s)/(rho_f*nu*alpha)
   Nu_n = 0.54*Ra^(1/4)    galleggiamento instabile, 1e4 <= Ra < 1e7
   Nu_n = 0.15*Ra^(1/3)    galleggiamento instabile, 1e7 <= Ra <= 1e11
   Nu_n = 0.27*Ra^(1/4)    galleggiamento stabile,   1e5 <= Ra <= 1e10
   h_n = k*Nu_n/Ln
   ```

   Instabile significa rho_s < rho_a. La sostituzione del termine beta*DeltaT
   con la differenza di densita include l'effetto della composizione sul
   galleggiamento; e l'estensione ingegneristica adottata per questa miscela.
   Le correlazioni di piastra non costituiscono una validazione della piscina
   fortemente evaporante. Fuori campo Ra i valori sono estrapolati e segnalati
   negli avvisi del risultato. Non viene introdotto un minimo artificiale di h.
5. **Convezione forzata:** Lf = lunghezza_superficie_vento_m.

   ```text
   Re = u*Lf/nu; Pr = nu/alpha
   Nu_f = 0.664*Re^(1/2)*Pr^(1/3)               Re <= 5e5
   Nu_f = (0.037*Re^(4/5)-871)*Pr^(1/3)         5e5 < Re <= 1e8
   h_f = k*Nu_f/Lf
   ```

   Piastra isoterma con strato limite inizialmente laminare e transizione a
   Re = 5e5; campo comune assunto 0.6 <= Pr <= 60. A vento nullo h_f = 0.
   Il vento e la velocita libera assunta dal modello, senza conversioni logaritmiche.
6. **Scelta fra i due criteri:**

   ```text
   combinata: h0 = (h_n^3.5 + h_f^3.5)^(1/3.5)
   massimo:   h0 = max(h_n, h_f)
   ```

   L'esponente 3.5 proviene dalla combinazione per superfici orizzontali in
   ASTM C680-08, Eq.28 e par.6.7.4.3. Qui combino gli h calcolati con Ln e Lf
   distinti: e l'adattamento dichiarato al modello della piscina, non
   l'applicazione integrale della norma per isolamenti. Il criterio del massimo
   e una stima approssimata riportata nell'Handbook of Heat Transfer, Eq.4.153.
   Non gli attribuisco un'incertezza garantita sulla vasca.
7. **Ackermann sul solo sensibile:**

   ```text
   phi = (m_ev/A)*cp_vapore_f/h0
   F = phi/(exp(phi)-1); F(0) = 1
   h = h0*F
   Q_conv = A*h*(Ts-Ta)
   ```

   Uso la forma numericamente stabile con exp(-phi) e una serie vicino a zero.
   La convenzione e m_ev positivo uscente. La correzione e quella del film
   monodimensionale a proprieta costanti; non cambia la legge di Shah.
8. **Irraggiamento:** Q_rad = epsilon*sigma*A*(Ts^4-Trad^4),
   sigma = 5.670374419e-8 W/(m2 K4), ambiente radiativo equivalente con vista
   unitaria. epsilon = 0.96 e il valore iniziale riportato da CIBSE per acqua.

## Bilancio e controlli

```text
dM/dt = -m_ev
M*dh_p/dt = Q_serpentina - Q_conv - Q_rad - m_ev*(h_v-h_p)
dE_vapore/dt = m_ev*h_v
dE_conv/dt = Q_conv
dE_rad/dt = Q_rad
```

Nel residuo globale sommo accumuli del circuito, metallo e M*h_p della piscina,
sottraggo l'energia del riscaldatore e aggiungo E_vapore + E_conv + E_rad.
L'energia del vapore e entalpica: non sommo di nuovo il calore latente.
Gli accumulatori convettivo e radiativo sono integrati da LSODA, non ricavati
solo con quadratura dei campioni CSV. L'inizio della condensazione ferma sempre
il calcolo. `correlation_validity` in `config.py` sceglie se fermarsi ai limiti
empirici di Shah e delle altre correlazioni, oppure proseguire con un avviso.

Gli output contengono potenze, energie cumulate, portata evaporata, h naturale,
forzato, combinato e corretto, phi, F, Ra, Re e nome del criterio.
Una nuova esecuzione di `main.py` salva in
`results/scambi_atmosferici/<criterio>_vento<velocita>ms/`.
Cambiare solo il criterio e ripetere `main.py` conserva i due risultati distinti.
Altri cambi di input nello stesso caso aggiornano quella cartella.

## Verifica riproducibile

```powershell
& '.\.venv\Scripts\python.exe' .\verifica\scambi_atmosferici.py
```

Test delle correlazioni, soluzione indipendente dell'equazione del film,
confronto Shah col codice conservato, bilanci massa/energia e quadratura
indipendente delle potenze. Matrice di otto ore: 8, 10, 12 m, due criteri,
vento 0 e 1 m/s. Seguono raffinamento temporale/tabelle, vento 3 m/s e arresti
in raffreddamento. Esito in `verifica/SCAMBI_ATMOSFERICI_ESITO.md`; dati e input
in `results/verifica_scambi_atmosferici/`.

## Riferimenti e portata delle evidenze

- ASHRAE Handbook Fundamentals 2025, capitolo 6, Eq.35-36 e tabelle 3-4:
  [Mass Transfer](https://handbook.ashrae.org/handbooks/F25/SI/F25_Ch06/F25_Ch06_si.aspx).
  Shah: superficie libera, dati complessivi 7.1..94.2 C e vento fino a 8.5 m/s;
  gli estremi delle variabili non identificano una validazione di ogni loro combinazione.
- Incropera et al., Fundamentals of Heat and Mass Transfer: piastra isoterma
  esterna, convezione naturale di superficie orizzontale e bilancio superficiale.
  I campi usati sono riportati sopra; per la combinazione 3.5 si usa la fonte ASTM.
- [ASTM C680-08](https://studylib.net/doc/27789096/c680), Eq.28 e par.6.7.4:
  combinazione dei contributi. Campo originario: scambi da superfici di isolamenti.
- Rohsenow, Hartnett, Cho (eds.),
  [Handbook of Heat Transfer](https://k204.ru/books/English/handbook%20of%20HeatTransfer.pdf),
  Eq.4.153: criterio del massimo come stima della convezione combinata.
- [Mechanical Engineering Handbook, cap.4](https://k204.ru/books/English/Ch04.pdf),
  sezione 4.7: scambio simultaneo, densita dipendente dalla composizione e
  bilancio di energia all'interfaccia.
- Brouwers e Chesters, 1992, IJHMT 35, 1-11,
  [The classical film model](https://ris.utwente.nl/ws/files/6856619/Journal5New2.pdf),
  Eq.24-26: correzione termica del film, con conversione del segno alla convenzione evaporante.
  Il nome Ackermann e riportato anche nell'Handbook of Industrial Drying,
  Mujumdar, seconda edizione, cap.1 par.2.4. Non si usa NACA TN3208 come
  prova sperimentale: il corrigendum invalida i suoi dati di trasferimento.
- [CIBSE Guide C 2007](https://s3.amazonaws.com/fonteva-customer-media/00D8E0000008w4FUAQ/Guide%20C%202007%20b.pdf),
  par.3.3.4.7: contributi separati di superficie libera ed emissivita acqua 0.96.
- [IDAES: Wassiljewa-Mason-Saxena](https://idaes-pse.readthedocs.io/en/2.7.0/explanations/components/property_package/general/transport_properties/thermal_conductivity_wms.html):
  regola di miscelamento della conducibilita con la funzione di Wilke.

Shah ha riscontro sperimentale per l'evaporazione. Il modello complessivo qui
implementato combina correlazioni e teoria del film: la sua verifica numerica
e distinta dalla futura validazione sperimentale o dal confronto CFD.
