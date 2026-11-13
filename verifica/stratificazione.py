"""Verifiche riproducibili del modello a strati, senza modificare config.py.

python verifica/stratificazione.py --rapida: casi analitici e strutturali.
Senza --rapida aggiunge transitori reali, confronto 0D e raffinamenti.
I benchmark numerici non sono una validazione sperimentale della piscina.
"""
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import time
import unittest
import numpy as np

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
import config
import piscina
from piscina import prepara_piscina, geometria, trasporto, passo_implicito
from correlations import Table, temperatura_saturazione
from solver import simula, controlla_input
from main import esporta


def parametri(**modifiche):
    dati = {k:v for k,v in vars(config).items() if not k.startswith('_')}
    return SimpleNamespace(**(dati | modifiche))


class ProprietaCostanti:
    """Fluido analitico: rho e lambda costanti; cp anche variabile per una prova."""
    def __init__(self, b=0.):
        self.b = b

    def h_from_t(self, T):
        T = np.asarray(T)
        return 4000*T+self.b*T*T

    def at_h(self, h, solver_trial=False):
        h = np.asarray(h)
        return h/4000 if self.b == 0 else 2*h/(4000+np.sqrt(4000**2+4*self.b*h))

    def at_t(self, T):
        T = np.asarray(T)
        return dict(rho=np.full_like(T,1000.), k=np.full_like(T,.6), cp=4000+2*self.b*T)


def caso_analitico(temperature, b=0.):
    c = parametri(n_strati_sotto_serpentina=1, n_strati_sopra_serpentina=2,
                  portata_kg_s=0., modello_piscina='stratificata')
    tabella = ProprietaCostanti(b)
    p = prepara_piscina(c, 8., tabella)
    h = tabella.h_from_t(np.array(temperature, dtype=float))
    massa = 1000*(8*.30-p['volume_tubo'])
    stato = np.concatenate(([0.],h,[massa,0.,0.,0.,0.]))
    indici = dict(strati=slice(1,5), massa=5, cumulati=slice(6,10), pareti=slice(10,10))
    return c, p, stato, indici


def potenze_analitiche(p, indici, ingresso=None, UA=0., me=0., hv=2.6e6, perdita=0.):
    def sorgenti(stato):
        T=p['tabella'].at_h(stato[indici['strati']])
        q=np.zeros(p['n'])
        if ingresso is not None:
            q[p['indice_tubo']] = UA*(ingresso-T[p['indice_tubo']])
        q[-1] -= perdita+me*hv
        return dict(circuito=np.zeros(1), pareti=np.zeros(0), piscina=q,
                    portata_evaporata=me, cumulati=np.array([me,me*hv,perdita,0.]))
    return sorgenti


class Conservazione(unittest.TestCase):
    def test_limite_conducibilita_infinita_del_paper(self):
        # Soluzione indipendente: bilanci dei nodi + moltiplicatori di mixing.
        # Le tre temperature superiori comuni sono il limite Lambda -> infinito.
        c,p,vecchio,ix=caso_analitico([20,20,20,20])
        dt,UA,Tin,perdita=120.,150.,60.,100.
        sorgenti=potenze_analitiche(p,ix,Tin,UA,perdita=perdita)
        nuovo,info=passo_implicito(vecchio,dt,sorgenti,p,ix,np.ones(1),np.zeros(0))
        g=geometria(vecchio[ix['strati']],vecchio[ix['massa']],p)
        C=g['masse']*4000
        d=np.diff(g['quote'])/2
        G=8*.6/(d[:-1]+d[1:])
        A=np.zeros((6,6));rhs=np.zeros(6)
        A[:4,:4]=np.diag(C/dt);rhs[:4]=C/dt*20
        for j in range(3):
            A[j,j]+=G[j];A[j+1,j+1]+=G[j]
            A[j,j+1]-=G[j];A[j+1,j]-=G[j]
        A[1,1]+=UA;rhs[1]+=UA*Tin;rhs[3]-=perdita
        for k,j in enumerate([1,2]):
            A[j,4+k]=1;A[j+1,4+k]=-1
            A[4+k,j]=1;A[4+k,j+1]=-1
        riferimento=np.linalg.solve(A,rhs)
        np.testing.assert_allclose(p['tabella'].at_h(nuovo[ix['strati']]),riferimento[:4],atol=1e-8)
        np.testing.assert_allclose(info['mixing'][1:],riferimento[4:],atol=1e-5)

    def test_mixing_entalpico_cp_variabile(self):
        _,p,y,ix=caso_analitico([60,45,30,20],b=25.)
        prima=geometria(y[ix['strati']],y[ix['massa']],p)
        h_attesa=np.dot(prima['masse'],y[ix['strati']])/y[ix['massa']]
        q=potenze_analitiche(p,ix)
        nuovo,_=passo_implicito(y,30.,q,p,ix,np.ones(1),np.zeros(0))
        np.testing.assert_allclose(nuovo[ix['strati']],h_attesa,atol=1e-6)
        T_attesa=float(p['tabella'].at_h(h_attesa))
        self.assertGreater(abs(T_attesa-np.average([60,45,30,20],weights=prima['masse'])),.1)

    def test_diffusione_stabile_non_mescolata(self):
        _,p,y,ix=caso_analitico([20,30,40,50])
        q=potenze_analitiche(p,ix)
        nuovo,info=passo_implicito(y,30.,q,p,ix,np.ones(1),np.zeros(0))
        self.assertEqual(len(set(info['gruppi'])),4)
        self.assertGreater(nuovo[1],y[1])
        self.assertLess(nuovo[4],y[4])
        np.testing.assert_allclose(info['mixing'],0.,atol=1e-5)

    def test_rilascio_vincoli_durante_raffreddamento(self):
        _,p,y,ix=caso_analitico([20,40,40,40])
        q=potenze_analitiche(p,ix,ingresso=10.,UA=200.)
        nuovo,info=passo_implicito(y,60.,q,p,ix,np.ones(1),np.zeros(0))
        self.assertLess(nuovo[2],nuovo[3])
        self.assertEqual(len(set(info['gruppi'])),4)

    def test_evaporazione_massa_e_energia(self):
        _,p,y,ix=caso_analitico([40,40,40,40])
        dt,me,hv=60.,.01,2.6e6
        prima=geometria(y[ix['strati']],y[ix['massa']],p)
        q=potenze_analitiche(p,ix,me=me,hv=hv)
        nuovo,info=passo_implicito(y,dt,q,p,ix,np.ones(1),np.zeros(0))
        dopo=geometria(nuovo[ix['strati']],nuovo[ix['massa']],p)
        self.assertAlmostEqual(nuovo[ix['massa']],y[ix['massa']]-dt*me,places=8)
        delta=np.dot(dopo['masse'],nuovo[ix['strati']])-np.dot(prima['masse'],y[ix['strati']])
        self.assertAlmostEqual(delta,-dt*me*hv,places=4)
        self.assertAlmostEqual(nuovo[7],dt*me*hv,places=6)
        self.assertLess(dopo['livello'],prima['livello'])
        self.assertGreater(np.max(abs(info['portate'])),0)

    def test_geometria_iapws_e_flussi_opposti(self):
        c=parametri()
        tab=Table.construct(c.pressione_atm_Pa,.05,99.,.5)
        p=prepara_piscina(c,12.,tab)
        massa=float(tab.at_t(20.)['rho'])*(8*.30-p['volume_tubo'])
        h0=np.full(p['n'],tab.h_from_t(20.))
        h1=np.array([tab.h_from_t(T) for T in np.linspace(20,60,p['n'])])
        g0=geometria(h0,massa,p);g1=geometria(h1,massa-.1,p)
        self.assertAlmostEqual(g1['masse'].sum(),massa-.1,places=9)
        volume=(g1['masse']/g1['rho']).sum()
        self.assertAlmostEqual(volume+p['volume_tubo'],8*g1['livello'],places=12)
        q,_,_=trasporto(h1,g1,g0,30.,p)
        self.assertLess(abs(q.sum()),1e-8)
        self.assertAlmostEqual(g1['quote'][p['indice_tubo']],.05)
        self.assertAlmostEqual(g1['quote'][p['indice_tubo']+1],.1103)

    def test_jacobiano_contro_differenze_finite_indipendenti(self):
        originale=piscina.root
        controllato=[]
        def verifica(fun,x0,jac=None,**opzioni):
            if jac is not None and not controllato:
                for salto in [5.,90.]:
                    x=x0.copy()
                    x[-2*config.n_celle_serpentina:]+=salto
                    J=jac(x)
                    riferimento=np.empty_like(J)
                    for j in range(len(x)):
                        dx=1e-5
                        a=x.copy();b=x.copy();a[j]+=dx;b[j]-=dx
                        riferimento[:,j]=(fun(a)-fun(b))/(2*dx)
                    np.testing.assert_allclose(J,riferimento,rtol=.003,atol=2e-4)
                controllato.append(True)
            return originale(fun,x0,jac=jac,**opzioni)
        piscina.root=verifica
        try:
            simula(8.,parametri(durata_ore=.005,output_ogni_s=18.))
        finally:
            piscina.root=originale
        self.assertTrue(controllato)

    def test_jacobiano_con_regime_boiling_selezionato(self):
        originale=piscina.root
        controllato=[]
        def verifica(fun,x0,jac=None,**opzioni):
            if jac is not None and not controllato and np.max(x0[-2*config.n_celle_serpentina:])>106.:
                J=jac(x0)
                riferimento=np.empty_like(J)
                for j in range(len(x0)):
                    a=x0.copy();b=x0.copy();a[j]+=1e-5;b[j]-=1e-5
                    riferimento[:,j]=(fun(a)-fun(b))/2e-5
                np.testing.assert_allclose(J,riferimento,rtol=.003,atol=2e-4)
                controllato.append(True)
            return originale(fun,x0,jac=jac,**opzioni)
        piscina.root=verifica
        try:
            simula(8.,parametri(durata_ore=.1,output_ogni_s=120.,piscina_t0_C=80.,
                               temperatura_iniziale_secondario_C=150.))
        finally:
            piscina.root=originale
        self.assertTrue(controllato)

    def test_input_stratificazione(self):
        for modifica in [dict(modello_piscina='altro'),dict(n_strati_sotto_serpentina=0),
                         dict(n_strati_sopra_serpentina=1.5),dict(passo_stratificazione_s=0)]:
            with self.assertRaises(ValueError):
                controlla_input(parametri(**modifica),8.)

    def test_arresto_tra_due_output(self):
        c,p,y,ix=caso_analitico([40,40,40,40])
        c.durata_ore=1/60
        c.output_ogni_s=60.
        c.max_passo_s=c.passo_stratificazione_s=30.
        me=.01
        limite=y[ix['massa']]-.175
        def evento(t,stato):
            return stato[ix['massa']]-limite
        q=potenze_analitiche(p,ix,me=me)
        r=piscina.integra_strati(q,y,p,ix,np.ones(1),np.zeros(0),[evento],c)
        self.assertAlmostEqual(r.t[-1],17.5,places=4)
        self.assertGreaterEqual(evento(r.t[-1],r.y[:,-1]),-1e-8)
        self.assertEqual(len(r.t_events[0]),1)
        self.assertEqual(len(r.t),2)
        self.assertAlmostEqual(r.y[6,-1],.175,places=6)

    def test_arresto_scopertura(self):
        c,p,y,ix=caso_analitico([40,40,40,40])
        c.durata_ore=1/60
        c.output_ogni_s=60.
        c.max_passo_s=c.passo_stratificazione_s=30.
        me=100.
        def evento(t,stato):
            return geometria(stato[ix['strati']],stato[ix['massa']],p,True)['livello']-p['cielo']
        q=potenze_analitiche(p,ix,me=me,hv=160000.)
        r=piscina.integra_strati(q,y,p,ix,np.ones(1),np.zeros(0),[evento],c)
        self.assertAlmostEqual(r.t[-1],1000*8*(.30-p['cielo'])/me,places=4)
        self.assertGreaterEqual(evento(r.t[-1],r.y[:,-1]),0.)
        self.assertEqual(len(r.t_events[0]),1)

    def test_arresti_fisici_in_raffreddamento(self):
        casi=[('SHAH_7_1_C',dict(piscina_t0_C=7.2,aria_t_C=5.,umidita_relativa=.1,
                              temperatura_iniziale_secondario_C=7.2,temperatura_radiativa_C=5.)),
              ('CONDENSA_SUPERFICIALE',dict(piscina_t0_C=20.,aria_t_C=30.,umidita_relativa=.5,
                                          temperatura_iniziale_secondario_C=20.,temperatura_radiativa_C=-100.))]
        for evento,modifica in casi:
            r=simula(8.,parametri(potenza_riscaldatore_kw=0.,vento_a_03m_m_s=3.,**modifica))
            self.assertTrue(r['evento'].startswith(evento))
            self.assertLess(r['tempo_s'][-1],8*3600)
            self.assertLess(np.max(abs(r['residuo_massa_kg'])),1e-6)
            self.assertLess(np.max(abs(r['residuo_J'])),1.)


def transitori(casi=None, nome_esiti='esiti.json'):
    out=RADICE/'results'/'verifica_stratificazione'
    out.mkdir(parents=True,exist_ok=True)
    if casi is None:
        casi=[('strati_L8',8.,{}),('strati_L10',10.,{}),('strati_L12',12.,{}),
          ('uniforme_L8',8.,dict(modello_piscina='uniforme')),
          ('tempo_meta_L8',8.,dict(passo_stratificazione_s=15.)),
          ('tempo_quarto_L8',8.,dict(passo_stratificazione_s=7.5)),
          ('spazio_grosso_L8',8.,dict(n_strati_sotto_serpentina=max(1,config.n_strati_sotto_serpentina//2),
                                    n_strati_sopra_serpentina=max(1,config.n_strati_sopra_serpentina//2))),
          ('spazio_fine_L8',8.,dict(n_strati_sotto_serpentina=2*config.n_strati_sotto_serpentina,
                                  n_strati_sopra_serpentina=2*config.n_strati_sopra_serpentina)),
          ('vento_L8',8.,dict(vento_a_03m_m_s=3.))]
    esiti={}
    risultati={}
    for nome,L,modifiche in casi:
        c=parametri(**modifiche)
        print(nome,flush=True)
        tic=time.perf_counter();r=simula(L,c);secondi=time.perf_counter()-tic
        assert np.max(abs(r['residuo_massa_kg']))<1e-5
        assert np.max(abs(r['residuo_J']))<2e-5*max(c.potenza_riscaldatore_kw*1000*r['tempo_s'][-1],1.)
        assert np.min(np.diff(r['T_strati_C'],axis=0),initial=0)>-1e-6
        esporta(r,out/nome/'csv')
        np.savez_compressed(out/nome/'risultati.npz',**{k:v for k,v in r.items() if isinstance(v,np.ndarray)})
        (out/nome/'input.json').write_text(json.dumps(vars(c),indent=2),encoding='utf-8')
        esiti[nome]=dict(secondi=secondi,evento=r['evento'],tempo_h=r['tempo_s'][-1]/3600,
                         T_media_C=float(r['T_piscina_C'][-1]),T_superficie_C=float(r['T_superficie_C'][-1]),
                         T_fondo_C=float(r['T_strati_C'][0,-1]),evaporata_kg=float(r['evaporata_kg'][-1]),
                         livello_cm=float(r['livello_m'][-1]*100),
                         max_residuo_J=float(np.max(abs(r['residuo_J']))),
                         max_residuo_massa_kg=float(np.max(abs(r['residuo_massa_kg']))),
                         n_valutazioni=int(r['n_valutazioni']))
        print(json.dumps(esiti[nome]),flush=True)
        risultati[nome]=r
        (out/nome_esiti).write_text(json.dumps(esiti,indent=2),encoding='utf-8')
    return esiti,risultati


if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Conservazione)
    esito=unittest.TextTestRunner(verbosity=2).run(suite)
    if not esito.wasSuccessful():
        raise SystemExit(1)
    if '--rapida' not in sys.argv:
        transitori()
        from rapporto_stratificazione import rapporto
        rapporto()
