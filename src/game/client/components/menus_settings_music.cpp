#include "menus.h"

#include <engine/keys.h>
#include <engine/shared/config.h>
#include <engine/shared/localization.h>

#include <game/client/components/binds.h>
#include <game/client/components/key_binder.h>
#include <game/client/gameclient.h>
#include <game/client/ui.h>
#include <game/localization.h>

static CBindSlot FindBindForCommand(CBinds &Binds, const char *pCommand)
{
	for(int Modifier = 0; Modifier < KeyModifier::COMBINATION_COUNT; ++Modifier)
	{
		for(int Key = KEY_FIRST; Key < KEY_LAST; ++Key)
		{
			if(str_comp(Binds.Get(Key, Modifier), pCommand) == 0)
				return CBindSlot(Key, Modifier);
		}
	}
	return EMPTY_BIND_SLOT;
}

void CMenus::RenderSettingsMusic(CUIRect MainView)
{
	CUIRect Label, Button;
	MainView.HSplitTop(24.0f, &Label, &MainView);
	Ui()->DoLabel(&Label, Localize("Music"), 18.0f, TEXTALIGN_ML);
	MainView.HSplitTop(8.0f, nullptr, &MainView);
	MainView.HSplitTop(18.0f, &Label, &MainView);
	Ui()->DoLabel(&Label, Localize("Hold Alt to show the cursor and control the music widget."), 12.0f, TEXTALIGN_ML);
	MainView.HSplitTop(16.0f, nullptr, &MainView);

	struct SMusicBind
	{
		const char *m_pLabel;
		const char *m_pCommand;
		CButtonContainer m_Reader;
		CButtonContainer m_Reset;
	};
	static SMusicBind s_aBinds[] = {
		{Localizable("Previous track"), "music_prev", {}, {}},
		{Localizable("Next track"), "music_next", {}, {}},
		{Localizable("Play/Pause"), "music_pause", {}, {}},
		{Localizable("Like track"), "music_like", {}, {}},
	};

	for(SMusicBind &Bind : s_aBinds)
	{
		CUIRect Row, KeyReader;
		MainView.HSplitTop(22.0f, &Row, &MainView);
		MainView.HSplitTop(6.0f, nullptr, &MainView);
		Row.VSplitLeft(220.0f, &Label, &KeyReader);
		KeyReader.VSplitLeft(160.0f, &KeyReader, nullptr);
		Ui()->DoLabel(&Label, Localize(Bind.m_pLabel), 13.0f, TEXTALIGN_ML);

		const CBindSlot CurrentBind = FindBindForCommand(GameClient()->m_Binds, Bind.m_pCommand);
		const CKeyBinder::CKeyReaderResult Result = GameClient()->m_KeyBinder.DoKeyReader(&Bind.m_Reader, &Bind.m_Reset, &KeyReader, CurrentBind, false);
		if(Result.m_Bind != CurrentBind)
		{
			if(CurrentBind.m_Key != KEY_UNKNOWN)
				GameClient()->m_Binds.Bind(CurrentBind.m_Key, "", false, CurrentBind.m_ModifierMask);
			if(Result.m_Bind.m_Key != KEY_UNKNOWN)
				GameClient()->m_Binds.Bind(Result.m_Bind.m_Key, Bind.m_pCommand, false, Result.m_Bind.m_ModifierMask);
		}
	}
}
