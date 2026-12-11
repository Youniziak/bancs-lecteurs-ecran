// La voix du banc JAWS : une voix SAPI 5 qui ne fait aucun son.
// Chaque texte qu'un lecteur d'écran lui donne à dire part, en UTF-8, vers le canal nommé \\.\pipe\my_pipe, sous la
// forme « speech:<texte> » ; voix/serveur_voix.js l'écrit dans un fichier, que le banc relit.
// L'idée et le format des messages viennent de la voix « Bocoup Automation Voice » du projet aria-at-automation-driver
// (W3C, licence MIT). Ce code est écrit à neuf, sans ATL : la voix de Bocoup demande ATL, absent du compilateur des
// machines de GitHub (premier essai : « Cannot open include file: 'atlbase.h' »).
//
// Construction (dans un environnement de Visual Studio, voir construire_voix.ps1) :
//   cl /nologo /O2 /EHsc /MT /LD /utf-8 voix_banc.cpp /link /DEF:voix_banc.def ole32.lib
// Inscription : installer_voix.ps1 (identifiant {6E5D1B8A-3C2F-4A9B-9F21-7B0C5E4D2A91}, inventé pour ce banc).
#include <windows.h>
#include <mmsystem.h>
#include <sapi.h>
#include <sapiddk.h>
#include <cwctype>
#include <new>
#include <string>

static const CLSID CLSID_VoixBanc = {0x6e5d1b8a, 0x3c2f, 0x4a9b, {0x9f, 0x21, 0x7b, 0x0c, 0x5e, 0x4d, 0x2a, 0x91}};
// SPDFID_WaveFormatEx (format audio « WAVEFORMATEX » de SAPI) : sapi.h le déclare sans le définir. Valeur reprise du
// code de Wine (dlls/sapi/mmaudio.c), qui le définit lui aussi lui-même.
static const GUID FORMAT_ONDE_SAPI = {0xc31adbae, 0x527f, 0x4ff5, {0xa2, 0x30, 0xf6, 0x2b, 0xb6, 0x1f, 0xf7, 0x0c}};
static LONG g_objets = 0;
static LONG g_verrous = 0;

// Envoie un message au serveur. Sans serveur, le texte est perdu, sans jamais bloquer le lecteur d'écran.
static void envoie(const char* type, const WCHAR* texte, ULONG longueur) {
    std::string message(type);
    message += ':';
    if (texte && longueur) {
        int n = WideCharToMultiByte(CP_UTF8, 0, texte, (int)longueur, nullptr, 0, nullptr, nullptr);
        if (n > 0) {
            std::string u((size_t)n, '\0');
            WideCharToMultiByte(CP_UTF8, 0, texte, (int)longueur, &u[0], n, nullptr, nullptr);
            message += u;
        }
    }
    for (int essai = 0; essai < 4; essai++) {
        HANDLE canal = CreateFileW(L"\\\\.\\pipe\\my_pipe", GENERIC_WRITE, 0, nullptr, OPEN_EXISTING, 0, nullptr);
        if (canal != INVALID_HANDLE_VALUE) {
            DWORD ecrit = 0;
            WriteFile(canal, message.data(), (DWORD)message.size(), &ecrit, nullptr);
            CloseHandle(canal);
            return;
        }
        if (GetLastError() != ERROR_PIPE_BUSY) {
            return;
        }
        WaitNamedPipeW(L"\\\\.\\pipe\\my_pipe", 500);
    }
}

class Voix : public ISpTTSEngine, public ISpObjectWithToken {
    LONG refs_ = 1;
    ISpObjectToken* jeton_ = nullptr;

public:
    Voix() { InterlockedIncrement(&g_objets); }
    virtual ~Voix() {
        if (jeton_) {
            jeton_->Release();
        }
        InterlockedDecrement(&g_objets);
    }

    STDMETHODIMP QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) {
            return E_POINTER;
        }
        if (riid == __uuidof(IUnknown) || riid == __uuidof(ISpTTSEngine)) {
            *ppv = static_cast<ISpTTSEngine*>(this);
        } else if (riid == __uuidof(ISpObjectWithToken)) {
            *ppv = static_cast<ISpObjectWithToken*>(this);
        } else {
            *ppv = nullptr;
            return E_NOINTERFACE;
        }
        AddRef();
        return S_OK;
    }
    STDMETHODIMP_(ULONG) AddRef() override { return (ULONG)InterlockedIncrement(&refs_); }
    STDMETHODIMP_(ULONG) Release() override {
        LONG r = InterlockedDecrement(&refs_);
        if (r == 0) {
            delete this;
        }
        return (ULONG)r;
    }

    // ISpObjectWithToken : SAPI donne à la voix son jeton (son entrée dans le registre)
    STDMETHODIMP SetObjectToken(ISpObjectToken* jeton) override {
        if (jeton_) {
            jeton_->Release();
        }
        jeton_ = jeton;
        if (jeton_) {
            jeton_->AddRef();
        }
        const WCHAR* pret = L"voix du banc prête";
        envoie("lifecycle", pret, (ULONG)wcslen(pret));
        return S_OK;
    }
    STDMETHODIMP GetObjectToken(ISpObjectToken** jeton) override {
        if (!jeton) {
            return E_POINTER;
        }
        *jeton = jeton_;
        if (jeton_) {
            jeton_->AddRef();
            return S_OK;
        }
        return S_FALSE;
    }

    // ISpTTSEngine : le texte à dire arrive en morceaux. JAWS 2026 en donne souvent un par mot (vu le 11 décembre 2026 :
    // « Avant », « le », « choix »…). Les morceaux d'un même appel sont recollés, une espace entre deux, et partent en un
    // seul message : une phrase de JAWS reste une phrase. Les signets sont rendus, pour que la lecture continue (JAWS
    // suit sa lecture de toute la page par des signets).
    STDMETHODIMP Speak(DWORD, REFGUID, const WAVEFORMATEX*, const SPVTEXTFRAG* morceaux, ISpTTSEngineSite* site) override {
        if (!site) {
            return E_INVALIDARG;
        }
        std::wstring phrase;
        for (const SPVTEXTFRAG* m = morceaux; m; m = m->pNext) {
            if (site->GetActions() & SPVES_ABORT) {
                break;
            }
            if (m->State.eAction == SPVA_Bookmark) {
                ULONGLONG interet = 0;
                if (SUCCEEDED(site->GetEventInterest(&interet)) && (interet & (1ULL << SPEI_TTS_BOOKMARK))) {
                    std::wstring nom(m->pTextStart, m->ulTextLen);
                    SPEVENT ev = {};
                    ev.eEventId = SPEI_TTS_BOOKMARK;
                    ev.elParamType = SPET_LPARAM_IS_STRING;
                    ev.ullAudioStreamOffset = 0;
                    ev.wParam = (WPARAM)_wtol(nom.c_str());
                    ev.lParam = (LPARAM)nom.c_str();
                    site->AddEvents(&ev, 1);
                }
                continue;
            }
            if (m->State.eAction != SPVA_Speak && m->State.eAction != SPVA_SpellOut && m->State.eAction != SPVA_Pronounce) {
                continue;
            }
            if (m->ulTextLen && m->pTextStart) {
                if (!phrase.empty() && !iswspace(phrase.back()) && !iswspace(m->pTextStart[0])) {
                    phrase += L' ';
                }
                phrase.append(m->pTextStart, m->ulTextLen);
            }
        }
        if (!phrase.empty()) {
            envoie("speech", phrase.c_str(), (ULONG)phrase.size());
        }
        return S_OK;
    }

    STDMETHODIMP GetOutputFormat(const GUID*, const WAVEFORMATEX*, GUID* format, WAVEFORMATEX** wfx) override {
        if (!format || !wfx) {
            return E_POINTER;
        }
        WAVEFORMATEX* w = (WAVEFORMATEX*)CoTaskMemAlloc(sizeof(WAVEFORMATEX));
        if (!w) {
            return E_OUTOFMEMORY;
        }
        w->wFormatTag = WAVE_FORMAT_PCM;
        w->nChannels = 1;
        w->nSamplesPerSec = 11025;
        w->wBitsPerSample = 16;
        w->nBlockAlign = 2;
        w->nAvgBytesPerSec = 22050;
        w->cbSize = 0;
        *format = FORMAT_ONDE_SAPI;
        *wfx = w;
        return S_OK;
    }
};

class Fabrique : public IClassFactory {
public:
    STDMETHODIMP QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) {
            return E_POINTER;
        }
        if (riid == __uuidof(IUnknown) || riid == __uuidof(IClassFactory)) {
            *ppv = static_cast<IClassFactory*>(this);
            return S_OK;
        }
        *ppv = nullptr;
        return E_NOINTERFACE;
    }
    STDMETHODIMP_(ULONG) AddRef() override { return 2; }
    STDMETHODIMP_(ULONG) Release() override { return 1; }
    STDMETHODIMP CreateInstance(IUnknown* exterieur, REFIID riid, void** ppv) override {
        if (!ppv) {
            return E_POINTER;
        }
        *ppv = nullptr;
        if (exterieur) {
            return CLASS_E_NOAGGREGATION;
        }
        Voix* v = new (std::nothrow) Voix();
        if (!v) {
            return E_OUTOFMEMORY;
        }
        HRESULT hr = v->QueryInterface(riid, ppv);
        v->Release();
        return hr;
    }
    STDMETHODIMP LockServer(BOOL verrou) override {
        if (verrou) {
            InterlockedIncrement(&g_verrous);
        } else {
            InterlockedDecrement(&g_verrous);
        }
        return S_OK;
    }
};

static Fabrique g_fabrique;

STDAPI DllGetClassObject(REFCLSID clsid, REFIID riid, LPVOID* ppv) {
    if (clsid != CLSID_VoixBanc) {
        if (ppv) {
            *ppv = nullptr;
        }
        return CLASS_E_CLASSNOTAVAILABLE;
    }
    return g_fabrique.QueryInterface(riid, ppv);
}

STDAPI DllCanUnloadNow() { return (g_objets == 0 && g_verrous == 0) ? S_OK : S_FALSE; }
