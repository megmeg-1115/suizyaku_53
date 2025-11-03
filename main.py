import pygame
import sys
import random
import time

# -----------------------
# Basic settings
# -----------------------
WIDTH, HEIGHT = 780, 640
TABLE_COLOR = (20, 100, 40)

CARD_SCALE_W, CARD_SCALE_H = 80, 120
MISMATCH_WAIT = 0.8  # seconds to show mismatched pair before flipping back


def load_card_images():
    suits = ["clubs", "diamonds", "hearts", "spades"]
    ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

    images = {}
    for s in suits:
        for r in ranks:
            filename = f"{s}_{r}.png"
            try:
                img = pygame.image.load(filename).convert_alpha()
                img = pygame.transform.smoothscale(img, (CARD_SCALE_W, CARD_SCALE_H))
                card_id = f"{s}_{r}"
                images[card_id] = img
            except pygame.error:
                continue

    # card back
    try:
        back_img = pygame.image.load("back_dark.png").convert_alpha()
    except:
        back_img = pygame.image.load("back_light.png").convert_alpha()
    back_img = pygame.transform.smoothscale(back_img, (CARD_SCALE_W, CARD_SCALE_H))
    return images, back_img


class Card:
    def __init__(self, card_id, face_surf, back_surf, x, y):
        self.card_id = card_id
        self.face_surf = face_surf
        self.back_surf = back_surf
        self.rect = pygame.Rect(x, y, CARD_SCALE_W, CARD_SCALE_H)

        self.is_face_up = False     # 今表向きか
        self.is_matched = False     # 揃って確定したか

    def draw(self, screen, highlight=False, dim=False):
        """
        highlight=True のときは赤枠で囲む（不一致ペアを一時的に目立たせる）
        dim=True のときは半透明で少し暗くする（揃ったカード）
        """
        if self.is_face_up or self.is_matched:
            # 表
            if dim:
                # 半透明で描くために一旦コピーを作ってαを下げて貼る
                face_copy = self.face_surf.copy()
                face_copy.set_alpha(120)  # 少し透けさせる
                screen.blit(face_copy, self.rect.topleft)

                # うっすら暗くする半透明の黒い板を重ねる
                overlay = pygame.Surface((CARD_SCALE_W, CARD_SCALE_H), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 80))  # ちょっと暗い
                screen.blit(overlay, self.rect.topleft)
            else:
                screen.blit(self.face_surf, self.rect.topleft)
        else:
            # 裏
            screen.blit(self.back_surf, self.rect.topleft)

        # 不一致中の2枚は赤い枠で囲んで目立たせる
        if highlight:
            pygame.draw.rect(screen, (255, 60, 60), self.rect, 3, border_radius=6)

    def flip_up(self):
        if not self.is_matched:
            self.is_face_up = True

    def flip_down(self):
        if not self.is_matched:
            self.is_face_up = False


def make_board(all_cards_dict, back_img):
    """
    7 x 4 の盤面 = 28枚 (14ペア)
    ランダムに14種類選んで2枚ずつ入れる
    """
    available_ids = list(all_cards_dict.keys())
    random.shuffle(available_ids)

    pair_ids = available_ids[:14]
    card_pool = pair_ids * 2
    random.shuffle(card_pool)

    rows, cols = 4, 7
    start_x, start_y = 40, 60
    gap_x = CARD_SCALE_W + 15
    gap_y = CARD_SCALE_H + 15

    cards = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            if idx >= len(card_pool):
                break
            x = start_x + c * gap_x
            y = start_y + r * gap_y
            cid = card_pool[idx]
            card_obj = Card(cid, all_cards_dict[cid], back_img, x, y)
            cards.append(card_obj)
            idx += 1

    return cards


def all_matched(cards):
    return all(card.is_matched for card in cards)


def start_new_game():
    """ゲームの初期状態をまとめて作る"""
    all_cards_dict, back_img = load_card_images()
    cards = make_board(all_cards_dict, back_img)

    state = {
        "cards": cards,
        "back_img": back_img,
        "first_pick": None,
        "second_pick": None,
        "waiting_to_hide": False,
        "last_flip_time": 0.0,
        "flips": 0,
        "game_clear": False,
    }
    return state


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Memory Game (suizyaku_53)")
    clock = pygame.time.Clock()

    try:
        font = pygame.font.SysFont("meiryo", 22)
    except:
        font = pygame.font.SysFont(None, 22)

    state = start_new_game()

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        now = time.time()

        # 入力処理
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                # クリア後に R で再スタート
                if state["game_clear"] and event.key == pygame.K_r:
                    state = start_new_game()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # 左クリック
                if not state["waiting_to_hide"] and not state["game_clear"]:
                    pos = event.pos
                    for card in state["cards"]:
                        if card.rect.collidepoint(pos):
                            if (not card.is_face_up) and (not card.is_matched):
                                card.flip_up()

                                if state["first_pick"] is None:
                                    state["first_pick"] = card
                                elif state["second_pick"] is None and card is not state["first_pick"]:
                                    state["second_pick"] = card
                                    state["flips"] += 1

                                    # 一致チェック
                                    if state["first_pick"].card_id == state["second_pick"].card_id:
                                        # 揃い
                                        state["first_pick"].is_matched = True
                                        state["second_pick"].is_matched = True
                                        state["first_pick"] = None
                                        state["second_pick"] = None
                                    else:
                                        # はずれ → 少し待って裏に戻す
                                        state["waiting_to_hide"] = True
                                        state["last_flip_time"] = now
                                break

        # はずれ2枚を一定時間後に裏に戻す
        if state["waiting_to_hide"]:
            if now - state["last_flip_time"] >= MISMATCH_WAIT:
                if state["first_pick"] and not state["first_pick"].is_matched:
                    state["first_pick"].flip_down()
                if state["second_pick"] and not state["second_pick"].is_matched:
                    state["second_pick"].flip_down()
                state["first_pick"] = None
                state["second_pick"] = None
                state["waiting_to_hide"] = False

        # クリア判定
        if not state["game_clear"] and all_matched(state["cards"]):
            state["game_clear"] = True

        # -----------------------
        # 描画
        # -----------------------
        screen.fill(TABLE_COLOR)

        # カードの描画
        # ・そろったカードは dim=True で半透明＋少し暗く
        # ・はずれ待ち中の2枚は赤枠 highlight=True
        for card in state["cards"]:
            is_dim = card.is_matched
            is_highlight = False
            if state["waiting_to_hide"]:
                if card is state["first_pick"] or card is state["second_pick"]:
                    # 今「違った2枚」なら赤枠を出す
                    is_highlight = True
            card.draw(screen, highlight=is_highlight, dim=is_dim)

        # 上部の情報テキスト
        info_text = font.render(f"Flips: {state['flips']}", True, (255, 255, 255))
        screen.blit(info_text, (40, 15))

        if state["game_clear"]:
            clear_text = font.render("CLEAR!  Press R to restart", True, (255, 255, 0))
            # 少し中央寄りに
            screen.blit(clear_text, (200, 15))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
