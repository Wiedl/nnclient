#include "yandexmusic.h"

#include <base/math.h>
#include <base/str.h>
#include <base/thread.h>
#include <base/time.h>

#include <engine/console.h>
#include <engine/font_icons.h>
#include <engine/graphics.h>
#include <engine/input.h>
#include <engine/keys.h>
#include <engine/shared/config.h>
#include <engine/textrender.h>

#include <game/client/components/chat.h>
#include <game/client/components/console.h>
#include <game/client/components/menus.h>
#include <game/client/gameclient.h>
#include <game/client/render.h>
#include <game/client/ui.h>
#include <game/localization.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <string>
#include <thread>

#if defined(CONF_FAMILY_WINDOWS)
#include <base/windows.h>

#include <winrt/Windows.Foundation.Collections.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.Media.Control.h>
#include <winrt/base.h>

#include <windows.h>
#endif

#if defined(CONF_FAMILY_WINDOWS)
static bool ContainsNoCase(const char *pHaystack, const char *pNeedle)
{
	return str_find_nocase(pHaystack, pNeedle) != nullptr;
}

static bool IsYandexMusicAppId(const char *pAppId)
{
	if(pAppId[0] == '\0')
		return false;
	if(ContainsNoCase(pAppId, "browser"))
		return false;
	if(str_comp_nocase(pAppId, "ru.yandex.desktop.music") == 0)
		return true;
	return ContainsNoCase(pAppId, "yandex.music") || ContainsNoCase(pAppId, "yandex.desktop.music");
}

static bool IsYandexMusicProcessName(const wchar_t *pPath)
{
	const wchar_t *pName = pPath;
	for(const wchar_t *pChar = pPath; *pChar; ++pChar)
	{
		if(*pChar == L'\\' || *pChar == L'/')
			pName = pChar + 1;
	}
	return _wcsicmp(pName, L"Яндекс Музыка.exe") == 0 || _wcsicmp(pName, L"Y.Music.exe") == 0;
}

struct SFindYandexWindow
{
	HWND m_Hwnd = nullptr;
};

static BOOL CALLBACK FindYandexWindowProc(HWND Hwnd, LPARAM lParam)
{
	auto *pFind = reinterpret_cast<SFindYandexWindow *>(lParam);
	if(!IsWindowVisible(Hwnd))
		return TRUE;

	DWORD Pid = 0;
	GetWindowThreadProcessId(Hwnd, &Pid);
	if(Pid == 0)
		return TRUE;

	HANDLE hProcess = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, Pid);
	if(!hProcess)
		return TRUE;

	wchar_t aPath[MAX_PATH];
	DWORD PathSize = MAX_PATH;
	const BOOL Ok = QueryFullProcessImageNameW(hProcess, 0, aPath, &PathSize);
	CloseHandle(hProcess);
	if(!Ok || !IsYandexMusicProcessName(aPath))
		return TRUE;

	pFind->m_Hwnd = Hwnd;
	return FALSE;
}

static HWND FindYandexMusicWindow()
{
	SFindYandexWindow Find;
	EnumWindows(FindYandexWindowProc, reinterpret_cast<LPARAM>(&Find));
	return Find.m_Hwnd;
}

static BOOL CALLBACK PostKeyToChildProc(HWND Hwnd, LPARAM lParam)
{
	wchar_t aClass[128];
	if(GetClassNameW(Hwnd, aClass, 128) > 0 && wcsstr(aClass, L"Chrome_RenderWidgetHostHWND") != nullptr)
	{
		const WORD Vk = (WORD)lParam;
		const UINT Scan = MapVirtualKeyW(Vk, MAPVK_VK_TO_VSC);
		const LPARAM Down = 1 | (Scan << 16);
		const LPARAM Up = 1 | (Scan << 16) | (1 << 30) | (1 << 31);
		PostMessageW(Hwnd, WM_KEYDOWN, Vk, Down);
		PostMessageW(Hwnd, WM_KEYUP, Vk, Up);
	}
	return TRUE;
}

static void SendYandexMusicKey(WORD Vk)
{
	HWND Hwnd = FindYandexMusicWindow();
	if(!Hwnd)
		return;

	const UINT Scan = MapVirtualKeyW(Vk, MAPVK_VK_TO_VSC);
	const LPARAM Down = 1 | (Scan << 16);
	const LPARAM Up = 1 | (Scan << 16) | (1 << 30) | (1 << 31);
	PostMessageW(Hwnd, WM_KEYDOWN, Vk, Down);
	PostMessageW(Hwnd, WM_KEYUP, Vk, Up);
	EnumChildWindows(Hwnd, PostKeyToChildProc, Vk);

	if(GetForegroundWindow() != Hwnd)
	{
		INPUT aInputs[2] = {};
		aInputs[0].type = INPUT_KEYBOARD;
		aInputs[0].ki.wVk = Vk;
		aInputs[1].type = INPUT_KEYBOARD;
		aInputs[1].ki.wVk = Vk;
		aInputs[1].ki.dwFlags = KEYEVENTF_KEYUP;

		HWND Previous = GetForegroundWindow();
		SetForegroundWindow(Hwnd);
		Sleep(40);
		SendInput(2, aInputs, sizeof(INPUT));
		Sleep(40);
		if(Previous)
			SetForegroundWindow(Previous);
	}
}
#endif

void CYandexMusic::ConMusicNext(IConsole::IResult *pResult, void *pUserData)
{
	static_cast<CYandexMusic *>(pUserData)->QueueCommand(COMMAND_NEXT);
}

void CYandexMusic::ConMusicPrev(IConsole::IResult *pResult, void *pUserData)
{
	static_cast<CYandexMusic *>(pUserData)->QueueCommand(COMMAND_PREVIOUS);
}

void CYandexMusic::ConMusicPause(IConsole::IResult *pResult, void *pUserData)
{
	static_cast<CYandexMusic *>(pUserData)->QueueCommand(COMMAND_PLAYPAUSE);
}

void CYandexMusic::ConMusicLike(IConsole::IResult *pResult, void *pUserData)
{
	static_cast<CYandexMusic *>(pUserData)->QueueCommand(COMMAND_LIKE);
}

void CYandexMusic::OnConsoleInit()
{
	Console()->Register("music_next", "", CFGFLAG_CLIENT, ConMusicNext, this, "Skip to the next Yandex Music track");
	Console()->Register("music_prev", "", CFGFLAG_CLIENT, ConMusicPrev, this, "Skip to the previous Yandex Music track");
	Console()->Register("music_pause", "", CFGFLAG_CLIENT, ConMusicPause, this, "Play or pause Yandex Music");
	Console()->Register("music_like", "", CFGFLAG_CLIENT, ConMusicLike, this, "Like the current Yandex Music track");
}

void CYandexMusic::Worker(void *pUser)
{
	static_cast<CYandexMusic *>(pUser)->PollLoop();
}

void CYandexMusic::PollLoop()
{
#if defined(CONF_FAMILY_WINDOWS)
	try
	{
		winrt::init_apartment(winrt::apartment_type::multi_threaded);
	}
	catch(...)
	{
	}

	winrt::Windows::Media::Control::GlobalSystemMediaTransportControlsSessionManager Manager{nullptr};
	while(!m_Stop.load())
	{
		ECommand Command = (ECommand)m_PendingCommand.exchange(COMMAND_NONE);
		try
		{
			if(!Manager)
				Manager = winrt::Windows::Media::Control::GlobalSystemMediaTransportControlsSessionManager::RequestAsync().get();

			winrt::Windows::Media::Control::GlobalSystemMediaTransportControlsSession YandexSession{nullptr};
			if(Manager)
			{
				for(const auto &Session : Manager.GetSessions())
				{
					const std::string AppId = winrt::to_string(Session.SourceAppUserModelId());
					if(IsYandexMusicAppId(AppId.c_str()))
					{
						YandexSession = Session;
						break;
					}
				}
			}

			if(YandexSession)
			{
				if(Command == COMMAND_NEXT)
					YandexSession.TrySkipNextAsync().get();
				else if(Command == COMMAND_PREVIOUS)
					YandexSession.TrySkipPreviousAsync().get();
				else if(Command == COMMAND_LIKE)
					SendYandexMusicKey('F');
				else if(Command == COMMAND_PLAYPAUSE)
				{
					const auto Playback = YandexSession.GetPlaybackInfo();
					if(Playback && Playback.PlaybackStatus() == winrt::Windows::Media::Control::GlobalSystemMediaTransportControlsSessionPlaybackStatus::Playing)
						YandexSession.TryPauseAsync().get();
					else
						YandexSession.TryPlayAsync().get();
				}

				const auto Props = YandexSession.TryGetMediaPropertiesAsync().get();
				const auto Info = YandexSession.GetPlaybackInfo();
				const auto Timeline = YandexSession.GetTimelineProperties();
				const std::string Title = winrt::to_string(Props.Title());
				const std::string Artist = winrt::to_string(Props.Artist());
				const int64_t StartMs = Timeline ? Timeline.StartTime().count() / 10000 : 0;
				const int64_t EndMs = Timeline ? Timeline.EndTime().count() / 10000 : 0;
				int64_t PositionMs = Timeline ? Timeline.Position().count() / 10000 : 0;
				const bool Playing = Info && Info.PlaybackStatus() == winrt::Windows::Media::Control::GlobalSystemMediaTransportControlsSessionPlaybackStatus::Playing;
				if(Playing && Timeline)
				{
					const int64_t AgeMs = (winrt::clock::now() - Timeline.LastUpdatedTime()).count() / 10000;
					if(AgeMs > 0 && AgeMs < 24 * 60 * 60 * 1000)
						PositionMs += AgeMs;
				}

				CLockScope Lock(m_Lock);
				if(str_comp(m_aTitle, Title.c_str()) != 0)
					m_Liked = false;
				str_copy(m_aTitle, Title.c_str());
				str_copy(m_aArtist, Artist.c_str());
				m_SessionActive = true;
				m_Playing = Playing;
				m_PositionMs = PositionMs > StartMs ? PositionMs - StartMs : PositionMs;
				m_DurationMs = EndMs > StartMs ? EndMs - StartMs : EndMs;
				if(m_DurationMs > 0)
					m_PositionMs = std::clamp(m_PositionMs, (int64_t)0, m_DurationMs);
				m_TimelineTick = time_get();
			}
			else
			{
				if(Command == COMMAND_LIKE)
					SendYandexMusicKey('F');
				else if(Command == COMMAND_NEXT)
					SendYandexMusicKey('N');
				else if(Command == COMMAND_PREVIOUS)
					SendYandexMusicKey('P');
				else if(Command == COMMAND_PLAYPAUSE)
					SendYandexMusicKey('K');

				CLockScope Lock(m_Lock);
				m_SessionActive = FindYandexMusicWindow() != nullptr;
				m_Playing = false;
				m_PositionMs = 0;
				m_DurationMs = 0;
				m_DisplayPositionMs = 0;
				m_aTitle[0] = '\0';
				m_aArtist[0] = '\0';
				m_aProgressTitle[0] = '\0';
			}
		}
		catch(...)
		{
			Manager = nullptr;
			CLockScope Lock(m_Lock);
			m_SessionActive = false;
			m_Playing = false;
			m_PositionMs = 0;
			m_DurationMs = 0;
			m_DisplayPositionMs = 0;
			m_aProgressTitle[0] = '\0';
		}

		std::this_thread::sleep_for(std::chrono::milliseconds(350));
	}
#else
	(void)m_Stop;
#endif
}

void CYandexMusic::OnInit()
{
	m_DotSliderTexture = Graphics()->LoadTexture("dot_slider.png", IStorage::TYPE_ALL);
	m_Stop.store(false);
	m_pThread = thread_init(Worker, this, "yandex music");
}

void CYandexMusic::OnShutdown()
{
	Graphics()->UnloadTexture(&m_DotSliderTexture);
	m_Stop.store(true);
	if(m_pThread)
	{
		thread_wait(m_pThread);
		m_pThread = nullptr;
	}
}

void CYandexMusic::QueueCommand(ECommand Command)
{
	m_PendingCommand.store(Command);
	if(Command == COMMAND_LIKE)
		m_Liked = !m_Liked;
	else if(Command == COMMAND_PLAYPAUSE)
		m_Playing = !m_Playing;
}

bool CYandexMusic::WantsAltCursor() const
{
	if(Client()->State() != IClient::STATE_ONLINE && Client()->State() != IClient::STATE_DEMOPLAYBACK)
		return false;
	if(GameClient()->m_Menus.IsActive() || GameClient()->m_GameConsole.IsActive() || GameClient()->m_Chat.IsActive())
		return false;
	return Input()->AltIsPressed();
}

bool CYandexMusic::CursorActive() const
{
	return WantsAltCursor() || GameClient()->m_Menus.IsActive();
}

void CYandexMusic::SetUiMousePos(vec2 Pos)
{
	const vec2 WindowSize = vec2(Graphics()->WindowWidth(), Graphics()->WindowHeight());
	const CUIRect *pScreen = Ui()->Screen();
	const vec2 UpdatedMousePos = Ui()->UpdatedMousePos();
	Pos = Pos / vec2(pScreen->w, pScreen->h) * WindowSize;
	Ui()->OnCursorMove(Pos.x - UpdatedMousePos.x, Pos.y - UpdatedMousePos.y);
}

void CYandexMusic::OnUpdate()
{
	const bool WantCursor = WantsAltCursor();
	if(WantCursor && !m_AltCursor)
		SetUiMousePos(Ui()->Screen()->Center());
	m_AltCursor = WantCursor;
	if(m_AltCursor)
		Ui()->Update();
}

vec2 CYandexMusic::HudMousePos() const
{
	const float HudWidth = 300.0f * Graphics()->ScreenAspect();
	const CUIRect *pScreen = Ui()->Screen();
	const vec2 Mouse = Ui()->MousePos();
	return vec2(Mouse.x / pScreen->w * HudWidth, Mouse.y / pScreen->h * 300.0f);
}

void CYandexMusic::RenderButton(const CUIRect &Rect, const char *pIcon, bool Hot, bool Liked)
{
	Rect.Draw(Hot ? ColorRGBA(1.0f, 0.78f, 0.32f, 0.28f) : ColorRGBA(1.0f, 0.86f, 0.55f, 0.10f), IGraphics::CORNER_ALL, Rect.h * 0.35f);
	TextRender()->SetFontPreset(EFontPreset::ICON_FONT);
	TextRender()->TextColor(Liked ? ColorRGBA(1.0f, 0.55f, 0.42f, 1.0f) : ColorRGBA(1.0f, 0.93f, 0.78f, Hot ? 1.0f : 0.92f));
	const float IconSize = Rect.h * 0.62f;
	const float IconWidth = TextRender()->TextWidth(IconSize, pIcon);
	TextRender()->Text(Rect.x + (Rect.w - IconWidth) / 2.0f, Rect.y + (Rect.h - IconSize) / 2.0f - 0.4f, IconSize, pIcon);
	TextRender()->TextColor(1.0f, 1.0f, 1.0f, 1.0f);
	TextRender()->SetFontPreset(EFontPreset::DEFAULT_FONT);
}

void CYandexMusic::RenderMarquee(const CUIRect &TextRect, const char *pLabel, float FontSize)
{
	const float LabelWidth = TextRender()->TextWidth(FontSize, pLabel);
	const float TextY = TextRect.y + (TextRect.h - FontSize) / 2.0f - 0.3f;
	TextRender()->TextColor(1.0f, 0.93f, 0.80f, 0.96f);

	if(LabelWidth <= TextRect.w)
	{
		TextRender()->Text(TextRect.x + (TextRect.w - LabelWidth) / 2.0f, TextY, FontSize, pLabel);
		TextRender()->TextColor(1.0f, 1.0f, 1.0f, 1.0f);
		return;
	}

	const float HudWidth = 300.0f * Graphics()->ScreenAspect();
	const float ScaleX = Graphics()->ScreenWidth() / HudWidth;
	const float ScaleY = Graphics()->ScreenHeight() / 300.0f;
	Graphics()->ClipEnable(
		round_to_int(TextRect.x * ScaleX),
		round_to_int(TextRect.y * ScaleY),
		round_to_int(TextRect.w * ScaleX),
		round_to_int(TextRect.h * ScaleY));

	const float Gap = 28.0f;
	const float Cycle = LabelWidth + Gap;
	const float Offset = std::fmod(Client()->LocalTime() * 28.0f, Cycle);
	const float StartX = TextRect.x - LabelWidth + Offset;
	TextRender()->Text(StartX, TextY, FontSize, pLabel);
	TextRender()->Text(StartX + Cycle, TextY, FontSize, pLabel);
	Graphics()->ClipDisable();
	TextRender()->TextColor(1.0f, 1.0f, 1.0f, 1.0f);
}

bool CYandexMusic::HandleWidgetClick(const vec2 &Mouse)
{
	if(m_PrevButton.Inside(Mouse))
	{
		QueueCommand(COMMAND_PREVIOUS);
		return true;
	}
	if(m_PauseButton.Inside(Mouse))
	{
		QueueCommand(COMMAND_PLAYPAUSE);
		return true;
	}
	if(m_LikeButton.Inside(Mouse))
	{
		QueueCommand(COMMAND_LIKE);
		return true;
	}
	if(m_NextButton.Inside(Mouse))
	{
		QueueCommand(COMMAND_NEXT);
		return true;
	}
	return false;
}

void CYandexMusic::OnRender()
{
	if(Client()->State() != IClient::STATE_ONLINE && Client()->State() != IClient::STATE_DEMOPLAYBACK)
		return;
	if(!GameClient()->m_Snap.m_pGameInfoObj)
		return;

	char aTitle[128];
	char aArtist[128];
	bool SessionActive = false;
	bool Playing = false;
	int64_t PositionMs = 0;
	int64_t DurationMs = 0;
	int64_t TimelineTick = 0;
	{
		CLockScope Lock(m_Lock);
		str_copy(aTitle, m_aTitle);
		str_copy(aArtist, m_aArtist);
		SessionActive = m_SessionActive;
		Playing = m_Playing;
		PositionMs = m_PositionMs;
		DurationMs = m_DurationMs;
		TimelineTick = m_TimelineTick;
	}

	if(str_comp(m_aShownTitle, aTitle) != 0)
	{
		str_copy(m_aShownTitle, aTitle);
		m_Liked = false;
	}

	const float HudWidth = 300.0f * Graphics()->ScreenAspect();
	Graphics()->MapScreenToSize(HudWidth, 300.0f);

	char aLabel[256];
	if(aTitle[0] != '\0' && aArtist[0] != '\0')
		str_format(aLabel, sizeof(aLabel), "%s — %s", aTitle, aArtist);
	else if(aTitle[0] != '\0')
		str_copy(aLabel, aTitle);
	else if(SessionActive)
		str_copy(aLabel, Localize("Yandex Music"));
	else
		str_copy(aLabel, Localize("Yandex Music is not running"));

	const float FontSize = 6.0f;
	const float ButtonSize = 10.0f;
	const float Padding = 3.5f;
	const float Gap = 2.5f;
	const float TextAreaWidth = 92.0f;
	const float WidgetWidth = Padding + ButtonSize * 4.0f + Gap * 4.0f + TextAreaWidth + Padding;
	const float WidgetHeight = 15.0f;
	m_WidgetRect.w = WidgetWidth;
	m_WidgetRect.h = WidgetHeight;
	m_WidgetRect.x = HudWidth / 2.0f - WidgetWidth / 2.0f;
	m_WidgetRect.y = 14.0f;

	m_WidgetRect.Draw(ColorRGBA(0.16f, 0.10f, 0.06f, 0.78f), IGraphics::CORNER_ALL, 5.0f);

	if(DurationMs > 0)
	{
		int64_t LivePosition = PositionMs;
		if(Playing && TimelineTick > 0)
			LivePosition += (time_get() - TimelineTick) * 1000 / time_freq();
		LivePosition = std::clamp(LivePosition, (int64_t)0, DurationMs);

		if(str_comp(m_aProgressTitle, aTitle) != 0 || LivePosition + 1200 < m_DisplayPositionMs)
		{
			str_copy(m_aProgressTitle, aTitle);
			m_DisplayPositionMs = LivePosition;
		}
		else if(Playing)
			m_DisplayPositionMs = std::max(m_DisplayPositionMs, LivePosition);
		else
			m_DisplayPositionMs = LivePosition;

		const float Progress = std::clamp(m_DisplayPositionMs / (float)DurationMs, 0.0f, 1.0f);
		CUIRect Track, Fill;
		Track.x = m_WidgetRect.x + 6.0f;
		Track.y = m_WidgetRect.y + m_WidgetRect.h - 2.8f;
		Track.w = m_WidgetRect.w - 12.0f;
		Track.h = 1.6f;
		Track.Draw(ColorRGBA(1.0f, 0.55f, 0.78f, 0.28f), IGraphics::CORNER_ALL, 0.8f);
		Fill = Track;
		Fill.w = Track.w * Progress;
		if(Fill.w > 0.4f)
			Fill.Draw(ColorRGBA(1.0f, 0.35f, 0.65f, 0.95f), IGraphics::CORNER_ALL, 0.8f);

		// Progress knob. A rounded rect only has 8 corner segments and reads
		// as a faceted blob at this size, so the knob is the dot_slider.png
		// texture loaded from data/.
		const float HeadSize = 10.5f;
		const float HeadX = Track.x + Track.w * Progress - HeadSize / 2.0f;
		const float HeadY = Track.y + Track.h / 2.0f - HeadSize / 2.0f;
		if(m_DotSliderTexture.IsValid())
		{
			Graphics()->TextureSet(m_DotSliderTexture);
			Graphics()->QuadsBegin();
			Graphics()->SetColor(1.0f, 1.0f, 1.0f, 1.0f);
			Graphics()->QuadsSetSubset(0.0f, 0.0f, 1.0f, 1.0f);
			IGraphics::CQuadItem QuadItem(HeadX, HeadY, HeadSize, HeadSize);
			Graphics()->QuadsDrawTL(&QuadItem, 1);
			Graphics()->QuadsEnd();
		}
		else
		{
			Graphics()->TextureClear();
			Graphics()->QuadsBegin();
			Graphics()->SetColor(ColorRGBA(1.0f, 0.90f, 0.48f, 1.0f));
			Graphics()->DrawCircle(HeadX + HeadSize / 2.0f, HeadY + HeadSize / 2.0f, HeadSize / 2.0f, 64);
			Graphics()->QuadsEnd();
		}
	}

	// Keep the controls clear of the progress bar along the bottom edge.
	const float ButtonY = m_WidgetRect.y + 1.0f;
	m_PrevButton = {m_WidgetRect.x + Padding, ButtonY, ButtonSize, ButtonSize};
	m_PauseButton = {m_PrevButton.x + ButtonSize + Gap, ButtonY, ButtonSize, ButtonSize};
	m_NextButton = {m_WidgetRect.x + m_WidgetRect.w - Padding - ButtonSize, ButtonY, ButtonSize, ButtonSize};
	m_LikeButton = {m_NextButton.x - Gap - ButtonSize, ButtonY, ButtonSize, ButtonSize};

	const bool Cursor = CursorActive();
	const vec2 Mouse = HudMousePos();
	RenderButton(m_PrevButton, FontIcon::BACKWARD_STEP, Cursor && m_PrevButton.Inside(Mouse), false);
	RenderButton(m_PauseButton, Playing ? FontIcon::PAUSE : FontIcon::PLAY, Cursor && m_PauseButton.Inside(Mouse), false);
	RenderButton(m_LikeButton, FontIcon::HEART, Cursor && m_LikeButton.Inside(Mouse), m_Liked);
	RenderButton(m_NextButton, FontIcon::FORWARD_STEP, Cursor && m_NextButton.Inside(Mouse), false);

	CUIRect TextRect;
	TextRect.x = m_PauseButton.x + m_PauseButton.w + Gap;
	TextRect.y = ButtonY;
	TextRect.w = m_LikeButton.x - Gap - TextRect.x;
	TextRect.h = ButtonSize;
	RenderMarquee(TextRect, aLabel, FontSize);

	if(WantsAltCursor())
	{
		Ui()->MapScreen();
		RenderTools()->RenderCursor(Ui()->MousePos(), 24.0f);
	}
}

bool CYandexMusic::OnCursorMove(float x, float y, IInput::ECursorType CursorType)
{
	if(!WantsAltCursor())
		return false;

	Ui()->ConvertMouseMove(&x, &y, CursorType);
	Ui()->OnCursorMove(x, y);
	return true;
}

bool CYandexMusic::OnInput(const IInput::CEvent &Event)
{
	if(!CursorActive())
		return false;
	if(!(Event.m_Flags & IInput::FLAG_PRESS))
		return false;
	if(Event.m_Key != KEY_MOUSE_1 && Event.m_Key != KEY_MOUSE_2 && Event.m_Key != KEY_MOUSE_3)
		return false;

	if(Event.m_Key == KEY_MOUSE_1 && HandleWidgetClick(HudMousePos()))
		return true;

	return m_AltCursor;
}
