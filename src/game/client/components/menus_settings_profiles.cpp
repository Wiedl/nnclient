#include "menus.h"
#include "skinprofiles.h"

#include <engine/font_icons.h>
#include <engine/graphics.h>
#include <engine/shared/config.h>
#include <engine/storage.h>
#include <engine/textrender.h>

#include <game/client/animstate.h>
#include <game/client/components/countryflags.h>
#include <game/client/components/skins.h>
#include <game/client/gameclient.h>
#include <game/client/render.h>
#include <game/client/ui.h>
#include <game/client/ui_listbox.h>
#include <game/localization.h>

#include <algorithm>

void CMenus::RenderSettingsProfiles(CUIRect MainView)
{
	int *pCurrentUseCustomColor = m_Dummy ? &g_Config.m_ClDummyUseCustomColor : &g_Config.m_ClPlayerUseCustomColor;
	const char *pCurrentSkinName = m_Dummy ? g_Config.m_ClDummySkin : g_Config.m_ClPlayerSkin;
	const int CurrentColorBody = *pCurrentUseCustomColor ? (m_Dummy ? g_Config.m_ClDummyColorBody : g_Config.m_ClPlayerColorBody) : -1;
	const int CurrentColorFeet = *pCurrentUseCustomColor ? (m_Dummy ? g_Config.m_ClDummyColorFeet : g_Config.m_ClPlayerColorFeet) : -1;
	const int CurrentFlag = m_Dummy ? g_Config.m_ClDummyCountry : g_Config.m_PlayerCountry;
	const int Emote = m_Dummy ? g_Config.m_ClDummyDefaultEyes : g_Config.m_ClPlayerDefaultEyes;
	const char *pCurrentName = m_Dummy ? (g_Config.m_ClDummyName[0] ? g_Config.m_ClDummyName : Client()->DummyName()) : (g_Config.m_PlayerName[0] ? g_Config.m_PlayerName : Client()->PlayerName());
	const char *pCurrentClan = m_Dummy ? g_Config.m_ClDummyClan : g_Config.m_PlayerClan;

	const CProfile CurrentProfile(CurrentColorBody, CurrentColorFeet, CurrentFlag, Emote, pCurrentSkinName, pCurrentName, pCurrentClan);

	static int s_SelectedProfile = -1;
	const float LineSize = 20.0f;
	const float FontSize = 14.0f;
	CUIRect Label, Button;

	auto RenderProfile = [&](CUIRect Rect, const CProfile &Profile, bool Main) {
		auto RenderCross = [&](CUIRect Cross, float MaxSize = 0.0f) {
			float MaxExtent = std::max(Cross.w, Cross.h);
			if(MaxSize > 0.0f && MaxExtent > MaxSize)
				MaxExtent = MaxSize;
			TextRender()->TextColor(ColorRGBA(1.0f, 0.0f, 0.0f));
			TextRender()->SetFontPreset(EFontPreset::ICON_FONT);
			const auto TextBoundingBox = TextRender()->TextBoundingBox(MaxExtent * 0.8f, FontIcon::XMARK);
			TextRender()->Text(Cross.x + (Cross.w - TextBoundingBox.m_W) / 2.0f, Cross.y + (Cross.h - TextBoundingBox.m_H) / 2.0f, MaxExtent * 0.8f, FontIcon::XMARK);
			TextRender()->TextColor(TextRender()->DefaultTextColor());
			TextRender()->SetFontPreset(EFontPreset::DEFAULT_FONT);
		};

		CUIRect Skin;
		Rect.VSplitLeft(50.0f, &Skin, &Rect);
		if(!Main && Profile.m_SkinName[0] == '\0')
		{
			RenderCross(Skin, 20.0f);
		}
		else
		{
			CTeeRenderInfo TeeRenderInfo;
			const char *pSkinName = Profile.m_SkinName[0] ? Profile.m_SkinName : "default";
			const CSkin *pSkin = GameClient()->m_Skins.Find(pSkinName);
			if(pSkin == nullptr)
				pSkin = GameClient()->m_Skins.Find("default");
			TeeRenderInfo.Apply(pSkin);
			TeeRenderInfo.ApplyColors(Profile.m_BodyColor >= 0 && Profile.m_FeetColor >= 0, Profile.m_BodyColor, Profile.m_FeetColor);
			TeeRenderInfo.m_Size = 50.0f;
			const vec2 Pos = Skin.Center() + vec2(0.0f, TeeRenderInfo.m_Size / 10.0f);
			GameClient()->RenderTools()->RenderTee(CAnimState::GetIdle(), &TeeRenderInfo, std::max(0, Profile.m_Emote), vec2(1.0f, 0.0f), Pos);
		}

		Rect.VSplitLeft(5.0f, nullptr, &Rect);
		{
			CUIRect Colors;
			Rect.VSplitLeft(10.0f, &Colors, &Rect);
			CUIRect BodyColor{Colors.Center().x - 5.0f, Colors.Center().y - 11.0f, 10.0f, 10.0f};
			CUIRect FeetColor{Colors.Center().x - 5.0f, Colors.Center().y + 1.0f, 10.0f, 10.0f};
			if(Profile.m_BodyColor >= 0 && Profile.m_FeetColor >= 0)
			{
				Graphics()->DrawRect(BodyColor.x, BodyColor.y, BodyColor.w, BodyColor.h,
					color_cast<ColorRGBA>(ColorHSLA(Profile.m_BodyColor).UnclampLighting(ColorHSLA::DARKEST_LGT)).WithAlpha(1.0f),
					IGraphics::CORNER_ALL, 2.0f);
				Graphics()->DrawRect(FeetColor.x, FeetColor.y, FeetColor.w, FeetColor.h,
					color_cast<ColorRGBA>(ColorHSLA(Profile.m_FeetColor).UnclampLighting(ColorHSLA::DARKEST_LGT)).WithAlpha(1.0f),
					IGraphics::CORNER_ALL, 2.0f);
			}
			else
			{
				RenderCross(BodyColor);
				RenderCross(FeetColor);
			}
		}

		Rect.VSplitLeft(5.0f, nullptr, &Rect);
		{
			CUIRect Flag;
			Rect.VSplitRight(50.0f, &Rect, &Flag);
			Flag = {Flag.x, Flag.y + (Flag.h - 25.0f) / 2.0f, Flag.w, 25.0f};
			if(Profile.m_CountryFlag == -2)
				RenderCross(Flag, 20.0f);
			else
				GameClient()->m_CountryFlags.Render(Profile.m_CountryFlag, ColorRGBA(1.0f, 1.0f, 1.0f, 1.0f), Flag.x, Flag.y, Flag.w, Flag.h);
		}

		Rect.VSplitRight(5.0f, &Rect, nullptr);
		const float Height = Rect.h / 3.0f;
		char aBuf[256];
		Rect.HSplitTop(Height, &Label, &Rect);
		if(Main)
			str_format(aBuf, sizeof(aBuf), Localize("Name: %s"), Profile.m_Name);
		else
			str_copy(aBuf, Profile.m_Name);
		Ui()->DoLabel(&Label, aBuf, Main ? FontSize : Height, TEXTALIGN_ML);
		Rect.HSplitTop(Height, &Label, &Rect);
		if(Main)
			str_format(aBuf, sizeof(aBuf), Localize("Clan: %s"), Profile.m_Clan);
		else
			str_copy(aBuf, Profile.m_Clan);
		Ui()->DoLabel(&Label, aBuf, Main ? FontSize : Height, TEXTALIGN_ML);
		Rect.HSplitTop(Height, &Label, &Rect);
		if(Main)
		{
			str_format(aBuf, sizeof(aBuf), Localize("Skin: %s"), Profile.m_SkinName);
			Ui()->DoLabel(&Label, aBuf, FontSize, TEXTALIGN_ML);
		}
	};

	{
		CUIRect Top;
		MainView.HSplitTop(170.0f, &Top, &MainView);
		CUIRect Profiles, Settings, Actions;
		Top.VSplitLeft(280.0f, &Profiles, &Top);
		{
			CUIRect Skin;
			Profiles.HSplitTop(LineSize, &Label, &Profiles);
			Ui()->DoLabel(&Label, Localize("Your profile"), FontSize, TEXTALIGN_ML);
			Profiles.HSplitTop(4.0f, nullptr, &Profiles);
			Profiles.HSplitTop(50.0f, &Skin, &Profiles);
			RenderProfile(Skin, CurrentProfile, true);

			if(s_SelectedProfile != -1 && s_SelectedProfile < (int)GameClient()->m_SkinProfiles.m_Profiles.size())
			{
				Profiles.HSplitTop(4.0f, nullptr, &Profiles);
				Profiles.HSplitTop(LineSize, &Label, &Profiles);
				Ui()->DoLabel(&Label, Localize("After load"), FontSize, TEXTALIGN_ML);
				Profiles.HSplitTop(4.0f, nullptr, &Profiles);
				Profiles.HSplitTop(50.0f, &Skin, &Profiles);

				CProfile LoadProfile = CurrentProfile;
				const CProfile &Profile = GameClient()->m_SkinProfiles.m_Profiles[s_SelectedProfile];
				if(g_Config.m_ClProfileSkin && Profile.m_SkinName[0] != '\0')
					str_copy(LoadProfile.m_SkinName, Profile.m_SkinName);
				if(g_Config.m_ClProfileColors && Profile.m_BodyColor != -1 && Profile.m_FeetColor != -1)
				{
					LoadProfile.m_BodyColor = Profile.m_BodyColor;
					LoadProfile.m_FeetColor = Profile.m_FeetColor;
				}
				if(g_Config.m_ClProfileEmote && Profile.m_Emote >= 0)
					LoadProfile.m_Emote = Profile.m_Emote;
				if(g_Config.m_ClProfileName && Profile.m_Name[0] != '\0')
					str_copy(LoadProfile.m_Name, Profile.m_Name);
				if(g_Config.m_ClProfileClan && (Profile.m_Clan[0] != '\0' || g_Config.m_ClProfileOverwriteClanWithEmpty))
					str_copy(LoadProfile.m_Clan, Profile.m_Clan);
				if(g_Config.m_ClProfileFlag && Profile.m_CountryFlag != -2)
					LoadProfile.m_CountryFlag = Profile.m_CountryFlag;
				RenderProfile(Skin, LoadProfile, true);
			}
		}

		Top.VSplitLeft(16.0f, nullptr, &Top);
		Top.VSplitMid(&Settings, &Actions, 16.0f);
		{
			DoButton_CheckBoxAutoVMarginAndSet(&g_Config.m_ClProfileSkin, Localize("Save/Load Skin"), &g_Config.m_ClProfileSkin, &Settings, LineSize);
			DoButton_CheckBoxAutoVMarginAndSet(&g_Config.m_ClProfileColors, Localize("Save/Load Colors"), &g_Config.m_ClProfileColors, &Settings, LineSize);
			DoButton_CheckBoxAutoVMarginAndSet(&g_Config.m_ClProfileEmote, Localize("Save/Load Emote"), &g_Config.m_ClProfileEmote, &Settings, LineSize);
			DoButton_CheckBoxAutoVMarginAndSet(&g_Config.m_ClProfileName, Localize("Save/Load Name"), &g_Config.m_ClProfileName, &Settings, LineSize);
			DoButton_CheckBoxAutoVMarginAndSet(&g_Config.m_ClProfileClan, Localize("Save/Load Clan"), &g_Config.m_ClProfileClan, &Settings, LineSize);
			DoButton_CheckBoxAutoVMarginAndSet(&g_Config.m_ClProfileFlag, Localize("Save/Load Flag"), &g_Config.m_ClProfileFlag, &Settings, LineSize);
		}
		{
			Actions.HSplitTop(28.0f, &Button, &Actions);
			static CButtonContainer s_LoadButton;
			if(DoButton_Menu(&s_LoadButton, Localize("Load"), 0, &Button))
			{
				if(s_SelectedProfile != -1 && s_SelectedProfile < (int)GameClient()->m_SkinProfiles.m_Profiles.size())
				{
					GameClient()->m_SkinProfiles.ApplyProfile(m_Dummy, GameClient()->m_SkinProfiles.m_Profiles[s_SelectedProfile]);
					GameClient()->m_SkinProfiles.SaveProfiles();
				}
			}
			Actions.HSplitTop(5.0f, nullptr, &Actions);

			Actions.HSplitTop(28.0f, &Button, &Actions);
			static CButtonContainer s_SaveButton;
			if(DoButton_Menu(&s_SaveButton, Localize("Save"), 0, &Button))
			{
				GameClient()->m_SkinProfiles.AddProfile(
					g_Config.m_ClProfileColors ? CurrentColorBody : -1,
					g_Config.m_ClProfileColors ? CurrentColorFeet : -1,
					g_Config.m_ClProfileFlag ? CurrentFlag : -2,
					g_Config.m_ClProfileEmote ? Emote : -1,
					g_Config.m_ClProfileSkin ? pCurrentSkinName : "",
					g_Config.m_ClProfileName ? pCurrentName : "",
					g_Config.m_ClProfileClan ? pCurrentClan : "");
				s_SelectedProfile = (int)GameClient()->m_SkinProfiles.m_Profiles.size() - 1;
				GameClient()->m_SkinProfiles.SaveProfiles();
			}
			Actions.HSplitTop(5.0f, nullptr, &Actions);

			static int s_AllowDelete = 0;
			DoButton_CheckBoxAutoVMarginAndSet(&s_AllowDelete, Localize("Enable Deleting"), &s_AllowDelete, &Actions, LineSize);
			if(s_AllowDelete)
			{
				Actions.HSplitTop(28.0f, &Button, &Actions);
				static CButtonContainer s_DeleteButton;
				if(DoButton_Menu(&s_DeleteButton, Localize("Delete"), 0, &Button))
				{
					if(s_SelectedProfile != -1 && s_SelectedProfile < (int)GameClient()->m_SkinProfiles.m_Profiles.size())
					{
						GameClient()->m_SkinProfiles.m_Profiles.erase(GameClient()->m_SkinProfiles.m_Profiles.begin() + s_SelectedProfile);
						if(s_SelectedProfile >= (int)GameClient()->m_SkinProfiles.m_Profiles.size())
							s_SelectedProfile = (int)GameClient()->m_SkinProfiles.m_Profiles.size() - 1;
						GameClient()->m_SkinProfiles.SaveProfiles();
					}
				}
				Actions.HSplitTop(5.0f, nullptr, &Actions);

				Actions.HSplitTop(28.0f, &Button, &Actions);
				static CButtonContainer s_OverrideButton;
				if(DoButton_Menu(&s_OverrideButton, Localize("Override"), 0, &Button))
				{
					if(s_SelectedProfile != -1 && s_SelectedProfile < (int)GameClient()->m_SkinProfiles.m_Profiles.size())
					{
						GameClient()->m_SkinProfiles.m_Profiles[s_SelectedProfile] = CProfile(
							g_Config.m_ClProfileColors ? CurrentColorBody : -1,
							g_Config.m_ClProfileColors ? CurrentColorFeet : -1,
							g_Config.m_ClProfileFlag ? CurrentFlag : -2,
							g_Config.m_ClProfileEmote ? Emote : -1,
							g_Config.m_ClProfileSkin ? pCurrentSkinName : "",
							g_Config.m_ClProfileName ? pCurrentName : "",
							g_Config.m_ClProfileClan ? pCurrentClan : "");
						GameClient()->m_SkinProfiles.SaveProfiles();
					}
				}
			}
		}
	}

	MainView.HSplitTop(6.0f, nullptr, &MainView);
	{
		CUIRect Options;
		MainView.HSplitTop(LineSize, &Options, &MainView);

		Options.VSplitLeft(140.0f, &Button, &Options);
		if(DoButton_CheckBox(&m_Dummy, Localize("Dummy"), m_Dummy, &Button))
			m_Dummy ^= 1;

		Options.VSplitLeft(150.0f, &Button, &Options);
		static int s_CustomColorId = 0;
		if(DoButton_CheckBox(&s_CustomColorId, Localize("Custom colors"), *pCurrentUseCustomColor, &Button))
		{
			*pCurrentUseCustomColor ^= 1;
			SetNeedSendInfo();
		}

		if(DoButton_CheckBox(&g_Config.m_ClProfileOverwriteClanWithEmpty, Localize("Overwrite clan even if empty"), g_Config.m_ClProfileOverwriteClanWithEmpty, &Options))
			g_Config.m_ClProfileOverwriteClanWithEmpty ^= 1;
	}

	MainView.HSplitTop(6.0f, nullptr, &MainView);
	{
		CUIRect SelectorRect;
		MainView.HSplitBottom(LineSize + 6.0f, &MainView, &SelectorRect);
		SelectorRect.HSplitTop(6.0f, nullptr, &SelectorRect);
		static CButtonContainer s_ProfilesFile;
		SelectorRect.VSplitLeft(160.0f, &Button, &SelectorRect);
		if(DoButton_Menu(&s_ProfilesFile, Localize("Profiles file"), 0, &Button))
		{
			char aBuf[IO_MAX_PATH_LENGTH];
			Storage()->GetCompletePath(IStorage::TYPE_SAVE, CONFIG_FILE, aBuf, sizeof(aBuf));
			Client()->ViewFile(aBuf);
		}
	}

	const std::vector<CProfile> &ProfileList = GameClient()->m_SkinProfiles.m_Profiles;
	static CListBox s_ListBox;
	s_ListBox.DoStart(50.0f, ProfileList.size(), std::max(1, (int)(MainView.w / 220.0f)), 3, s_SelectedProfile, &MainView, true, IGraphics::CORNER_ALL, true);

	static int s_aProfileIds[1024];
	for(size_t i = 0; i < ProfileList.size(); ++i)
	{
		CListboxItem Item = s_ListBox.DoNextItem(&s_aProfileIds[i], s_SelectedProfile >= 0 && (size_t)s_SelectedProfile == i);
		if(!Item.m_Visible)
			continue;
		RenderProfile(Item.m_Rect, ProfileList[i], false);
	}

	s_SelectedProfile = s_ListBox.DoEnd();
	if(s_ListBox.WasItemActivated() && s_SelectedProfile != -1 && s_SelectedProfile < (int)ProfileList.size())
	{
		GameClient()->m_SkinProfiles.ApplyProfile(m_Dummy, ProfileList[s_SelectedProfile]);
		GameClient()->m_SkinProfiles.SaveProfiles();
	}
}
