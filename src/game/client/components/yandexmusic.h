#ifndef GAME_CLIENT_COMPONENTS_YANDEXMUSIC_H
#define GAME_CLIENT_COMPONENTS_YANDEXMUSIC_H

#include <base/lock.h>

#include <engine/console.h>
#include <engine/graphics.h>

#include <game/client/component.h>
#include <game/client/ui_rect.h>

#include <atomic>

class CYandexMusic : public CComponent
{
	enum ECommand
	{
		COMMAND_NONE = 0,
		COMMAND_PREVIOUS,
		COMMAND_NEXT,
		COMMAND_LIKE,
		COMMAND_PLAYPAUSE,
	};

	CLock m_Lock;
	void *m_pThread = nullptr;
	std::atomic<bool> m_Stop{false};
	std::atomic<int> m_PendingCommand{COMMAND_NONE};

	bool m_SessionActive = false;
	bool m_Playing = false;
	bool m_Liked = false;
	bool m_AltCursor = false;
	int64_t m_PositionMs = 0;
	int64_t m_DurationMs = 0;
	int64_t m_TimelineTick = 0;
	int64_t m_DisplayPositionMs = 0;
	char m_aTitle[128] = "";
	char m_aArtist[128] = "";
	char m_aShownTitle[128] = "";
	char m_aProgressTitle[128] = "";

	CUIRect m_PrevButton;
	CUIRect m_PauseButton;
	CUIRect m_LikeButton;
	CUIRect m_NextButton;
	CUIRect m_WidgetRect;

	IGraphics::CTextureHandle m_DotSliderTexture;

	static void ConMusicNext(IConsole::IResult *pResult, void *pUserData);
	static void ConMusicPrev(IConsole::IResult *pResult, void *pUserData);
	static void ConMusicPause(IConsole::IResult *pResult, void *pUserData);
	static void ConMusicLike(IConsole::IResult *pResult, void *pUserData);

	static void Worker(void *pUser);
	void PollLoop();
	void QueueCommand(ECommand Command);
	bool CursorActive() const;
	bool WantsAltCursor() const;
	void SetUiMousePos(vec2 Pos);
	vec2 HudMousePos() const;
	void RenderButton(const CUIRect &Rect, const char *pIcon, bool Hot, bool Liked);
	void RenderMarquee(const CUIRect &TextRect, const char *pLabel, float FontSize);
	bool HandleWidgetClick(const vec2 &Mouse);

public:
	int Sizeof() const override { return sizeof(*this); }
	void OnConsoleInit() override;
	void OnInit() override;
	void OnShutdown() override;
	void OnUpdate() override;
	void OnRender() override;
	bool OnCursorMove(float x, float y, IInput::ECursorType CursorType) override;
	bool OnInput(const IInput::CEvent &Event) override;
};

#endif
